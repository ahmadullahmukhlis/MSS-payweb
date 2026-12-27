"""Durable cache invalidation using the same transaction as application writes.

Workers retry an entire bounded set of keys when any deletion fails. This
requires idempotent cache deletion. Delayed deletion can evict a newly filled
entry, so this is eventual invalidation, not strong read consistency. Worker
availability and queue retry/dead-letter policies remain application concerns.
"""
from types import MappingProxyType
from sqlalchemy.orm import Session
from .queue import Queue,Job
from .orm_tools import sync_call
from .cache_transactional_invalidation import validate_invalidation_keys
import re


class QueuedInvalidationError(RuntimeError):
    pass


class QueuedInvalidation:
    def __init__(self,queue,caches,*,job_name="cache.invalidate"):
        if not isinstance(queue,Queue) or not isinstance(caches,dict) or not 1<=len(caches)<=64:
            raise ValueError("Expected queue and cache inventory")
        if not isinstance(job_name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,160}",job_name):
            raise ValueError("Invalid invalidation job")
        for name,cache in caches.items():
            if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",name) or not callable(getattr(cache,"forget",None)):
                raise ValueError("Invalid cache registry")
        self.queue=queue
        self.caches=MappingProxyType(dict(caches))
        self.job_name=job_name
        # Store the bound callback so dispatch can check accidental replacement.
        self.handler=self._handle

    def register(self):
        if not self.queue.register_if_missing(self.job_name,self.handler):
            raise ValueError("Invalidation job already registered")
        return self

    def _plan(self,cache,keys):
        if not isinstance(cache,str) or cache not in self.caches:
            raise ValueError("Unknown invalidation cache")
        keys=validate_invalidation_keys(keys)
        if any(any(ord(c)<32 or ord(c)==127 for c in key) for key in keys):
            raise ValueError("Invalid cache key")
        return keys

    def dispatch(self,session,cache,keys,*,actor,authorize):
        if (not isinstance(session,Session) or not session.is_active
                or not session.in_transaction()
                or session.get_bind(mapper=Job) is not self.queue.db.engine):
            raise RuntimeError("Active transaction on the queue database required")
        if not self.registered():
            raise RuntimeError("Invalidation handler unavailable")
        root=session.get_transaction()
        nested=session.get_nested_transaction()
        payload=self.preview(cache,keys,actor=actor,authorize=authorize)
        if session.get_transaction() is not root or session.get_nested_transaction() is not nested or not session.is_active:
            raise RuntimeError("Invalidation transaction changed")
        return self.queue.dispatch(self.job_name,payload,session=session)

    def _handle(self,payload):
        payload=self.validate_payload(payload)
        keys=payload["keys"]
        cache=self.caches[payload["cache"]]
        failed=0
        for key in keys:
            try:sync_call(cache.forget,key)
            except Exception:failed+=1
        if failed:raise QueuedInvalidationError("Cache invalidation incomplete")
        return {"invalidated":len(keys)}

    def registered(self):
        return self.queue.handlers.get(self.job_name) is self.handler and self.job_name not in self.queue.context_handlers

    def preview(self,cache,keys,*,actor,authorize):
        keys=self._plan(cache,keys)
        if actor is None or not callable(authorize) or any(sync_call(authorize,actor,cache,key) is not True for key in keys):
            raise PermissionError("Cache invalidation denied")
        return {"cache":cache,"keys":list(keys)}

    def validate_payload(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"cache","keys"} or not isinstance(payload["keys"],list):
            raise ValueError("Invalid invalidation payload")
        return {"cache":payload["cache"],"keys":list(self._plan(payload["cache"],payload["keys"]))}

    def inventory(self):
        return {"job_name":self.job_name,"registered":self.registered(),"caches":tuple(sorted(self.caches))}
