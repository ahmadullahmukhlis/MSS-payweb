"""Opt-in correlation metadata for trusted application queue producers.

Metadata is informational only. It is never an authenticated principal,
permission, tenant identity or authorization decision.
"""
import json
import re
from types import MappingProxyType

from . import request_context
from .queue import Queue
from .orm_tools import sync_call
from .storage_atomic_json_document import document_bytes, document_decode

_FIELDS = MappingProxyType({
    "request_id": "job_origin_request_id",
    "trace_id": "job_origin_trace_id",
    "correlation_id": "job_origin_correlation_id",
})
_VALUE = re.compile(r"[A-Za-z0-9_.:-]{1,128}")


class ContextJobs:
    def __init__(self, queue, *, fields=("request_id","trace_id","correlation_id"),
                 max_bytes=65536):
        if not isinstance(queue,Queue):
            raise TypeError("Expected Queue")
        if (not isinstance(fields,(tuple,list)) or len(fields)>len(_FIELDS)
                or any(not isinstance(f,str) or f not in _FIELDS for f in fields)
                or len(set(fields))!=len(fields)):
            raise ValueError("Invalid origin metadata selection")
        if type(max_bytes) is not int or not 128<=max_bytes<=262144:
            raise ValueError("Invalid context envelope budget")
        self.queue,self.fields,self.max_bytes=queue,tuple(fields),max_bytes
        self._handlers={}

    def _metadata(self, values):
        if not isinstance(values,dict) or not set(values)<=set(self.fields):
            raise ValueError("Unknown origin metadata")
        if any(not isinstance(v,str) or not _VALUE.fullmatch(v) for v in values.values()):
            raise ValueError("Invalid origin metadata")
        return dict(values)

    def _snapshot(self, envelope):
        if (not isinstance(envelope,dict) or set(envelope)!={"version","origin","payload"}
                or type(envelope["version"]) is not int or envelope["version"]!=1):
            raise ValueError("Invalid origin envelope")
        self._metadata(envelope["origin"])
        return document_decode(document_bytes(envelope,maximum=self.max_bytes),maximum=self.max_bytes)

    def prepare(self,payload):
        values=request_context.only(*self.fields)
        return self._snapshot({"version":1,"origin":self._metadata(values),"payload":payload})

    def register(self,name,handler,*,with_context=False):
        if (not callable(handler) or type(with_context) is not bool
                or not isinstance(name,str) or self.queue.registered(name)):
            raise ValueError("Invalid or duplicate contextual job")
        def execute(envelope,*args):
            checked=self._snapshot(envelope)
            context={_FIELDS[k]:v for k,v in checked["origin"].items()}
            with request_context.isolated(**context):
                return sync_call(handler,checked["payload"],*args)
        # Queue introspection uses with_context to decide whether to supply its
        # JobContext argument; preserve that flag for the wrapped handler.
        self.queue.register(name,execute,with_context=with_context)
        self._handlers[name]=execute

    def dispatch(self,name,payload=None,*,delay=0,session=None):
        if (not isinstance(name,str) or name not in self._handlers
                or self.queue.handlers.get(name) is not self._handlers[name]):
            raise ValueError("Unknown contextual job")
        return self.queue.dispatch(name,self.prepare(payload),delay=delay,session=session)
