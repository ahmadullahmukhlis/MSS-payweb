"""Explicit named Redis queue configuration for application bootstrap.

No connection is made at import time. Applications own the returned registry
and must close it on shutdown. URL credentials are excluded from repr/reports.
"""
from collections.abc import Mapping
from dataclasses import dataclass,field
from types import MappingProxyType
from urllib.parse import urlsplit
from .redis_job_queue import RedisQueue,_label,_integer


@dataclass(frozen=True)
class RedisQueueSettings:
    url:str=field(repr=False)
    namespace:str="pyweb"
    names:tuple=("default",)
    max_attempts:int=3
    lease_seconds:int=300
    max_bytes:int=1048576
    socket_timeout:int=5

    def __post_init__(self):
        try:
            if not isinstance(self.url,str) or not 1<=len(self.url)<=4096 or any(c.isspace() for c in self.url):
                raise ValueError()
            url=urlsplit(self.url)
            if url.scheme not in ("redis","rediss") or not url.hostname or url.query or url.fragment:
                raise ValueError()
            if url.port is not None and not 1<=url.port<=65535:raise ValueError()
            if url.path and (not url.path[1:].isascii() or not url.path[1:].isdigit()
                             or int(url.path[1:])>65535):raise ValueError()
        except (TypeError,ValueError,UnicodeError):
            raise ValueError("Invalid Redis queue URL") from None
        _label(self.namespace)
        if not isinstance(self.names,tuple) or not 1<=len(self.names)<=100:
            raise ValueError("Invalid queue names")
        for name in self.names:_label(name)
        if len(set(self.names))!=len(self.names):raise ValueError("Duplicate queue names")
        _integer(self.max_attempts,1,100)
        _integer(self.lease_seconds,1,86400)
        _integer(self.max_bytes,1,1048576)
        _integer(self.socket_timeout,1,60)

    @classmethod
    def from_mapping(cls,values):
        if not isinstance(values,Mapping):raise TypeError("Expected environment mapping")
        def number(key,default):
            value=values.get(key,str(default))
            if not isinstance(value,str) or not 1<=len(value)<=10 or not value.isascii() or not value.isdigit():
                raise ValueError("Invalid "+key)
            return int(value)
        names=values.get("PYWEB_REDIS_QUEUE_NAMES","default")
        if not isinstance(names,str) or len(names)>10100:raise ValueError("Invalid queue names")
        return cls(values.get("PYWEB_REDIS_QUEUE_URL"),values.get("PYWEB_REDIS_QUEUE_NAMESPACE","pyweb"),
            tuple(name.strip() for name in names.split(",")),
            number("PYWEB_REDIS_QUEUE_ATTEMPTS",3),number("PYWEB_REDIS_QUEUE_LEASE",300),
            number("PYWEB_REDIS_QUEUE_MAX_BYTES",1048576),number("PYWEB_REDIS_QUEUE_TIMEOUT",5))

    def public_snapshot(self):
        return {"namespace":self.namespace,"queues":self.names,"tls":self.url.startswith("rediss://"),
                "max_attempts":self.max_attempts,"lease_seconds":self.lease_seconds,
                "max_bytes":self.max_bytes,"socket_timeout":self.socket_timeout}


class RedisQueueRegistry:
    def __init__(self,settings,handlers,*,client=None):
        if not isinstance(settings,RedisQueueSettings):raise TypeError("Expected Redis settings")
        if not isinstance(handlers,Mapping) or set(handlers)!=set(settings.names):
            raise ValueError("Provide explicit handlers for each queue")
        inventories={}
        for name in settings.names:
            rows=handlers[name]
            if not isinstance(rows,Mapping) or len(rows)>1000:raise ValueError("Invalid handler inventory")
            inventories[name]=dict(rows)
            for key,handler in rows.items():
                RedisQueue._validate_handler(key,handler)
        self._owned=client is None
        if client is None:
            import redis
            client=redis.Redis.from_url(settings.url,socket_connect_timeout=settings.socket_timeout,
                socket_timeout=settings.socket_timeout,decode_responses=False)
        self.client=client
        self.settings=settings
        self._closed=False
        queues={}
        try:
            for name in settings.names:
                queue=RedisQueue(client,name,namespace=settings.namespace,max_attempts=settings.max_attempts,
                                 lease_seconds=settings.lease_seconds,max_bytes=settings.max_bytes)
                if inventories[name]:queue.register_many(inventories[name])
                queues[name]=queue
            self.queues=MappingProxyType(queues)
        except BaseException:
            if self._owned:
                try:client.close()
                except Exception:pass
            raise

    def get(self,name="default"):
        if self._closed:raise RuntimeError("Redis registry closed")
        return self.queues[_label(name)]

    def handler_inventory(self,names=None):
        """Inspect registered handler names without querying Redis."""
        if self._closed:raise RuntimeError("Redis registry closed")
        if names is None:names=tuple(self.queues)
        if not isinstance(names,(list,tuple)) or len(names)>100:
            raise ValueError("Invalid queue selection")
        names=tuple(_label(name) for name in names)
        if len(set(names))!=len(names):raise ValueError("Duplicate queue name")
        if any(name not in self.queues for name in names):raise KeyError("Unknown queue")
        return {name:self.queues[name].registered_names() for name in names}

    def attach(self,target):
        """Attach to a module or application object for Redis queue CLI discovery."""
        if self._closed:raise RuntimeError("Redis registry closed")
        if getattr(target,"redis_queues",None) is not None or getattr(target,"redis_queue",None) is not None:
            raise ValueError("Redis queue configuration already attached")
        target.redis_queues=self.queues
        return target

    def attached(self,target):
        """Temporarily expose this registry for discovery without transferring ownership."""
        from contextlib import contextmanager
        @contextmanager
        def scope():
            self.attach(target)
            try:yield target
            finally:self.detach(target)
        return scope()

    def detach(self,target):
        """Remove only this registry's queue mapping from a discovery target."""
        if getattr(target,"redis_queues",None) is not self.queues:return False
        delattr(target,"redis_queues")
        return True

    def close(self):
        if not self._closed:
            if self._owned:self.client.close()
            self._closed=True

    def __enter__(self):
        if self._closed:raise RuntimeError("Redis registry closed")
        return self

    def __exit__(self,*args):self.close()
