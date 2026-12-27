"""Scoped asynchronous leases using a shared process-local registry."""
from contextlib import asynccontextmanager
from hashlib import sha256
from .cache_async_lease_store import AsyncLeaseStore

class NamespacedLeases:
    """Namespaces isolate logical names; capacity is shared, not per tenant.

    These are cooperative leases, not distributed fencing tokens.
    Namespace configuration must be trusted application data.
    """
    def __init__(self,store,namespace):
        if not isinstance(store,AsyncLeaseStore):raise TypeError("Expected lease registry")
        if not isinstance(namespace,str) or not 1<=len(namespace.encode())<=256:raise ValueError("Invalid lease namespace")
        self.store=store;self.namespace=namespace

    def key(self,name):
        self.store._keys([name])
        raw=self.namespace.encode()
        return sha256(b"pyweb-lease-v1:"+len(raw).to_bytes(4,"big")+raw+name.encode()).hexdigest()

    def _keys(self,names):
        return {n:self.key(n) for n in self.store._keys(names)}

    def _tokens(self,tokens):
        checked=self.store._tokens(tokens)
        return {self.key(n):t for n,t in checked.items()}

    async def acquire_many(self,names,*,ttl=60):
        keys=self._keys(names)
        rows=await self.store.acquire_many(tuple(keys.values()),ttl=ttl)
        return None if rows is None else {n:rows[k] for n,k in keys.items()}

    async def acquire(self,name,*,ttl=60):
        rows=await self.acquire_many([name],ttl=ttl)
        return None if rows is None else rows[name]

    async def wait_many(self,names,**options):
        keys=self._keys(names)
        rows=await self.store.wait_many(tuple(keys.values()),**options)
        return None if rows is None else {n:rows[k] for n,k in keys.items()}

    async def renew_many(self,tokens,*,ttl=60):
        keys=self._keys(list(self.store._tokens(tokens)))
        rows=await self.store.renew_many(self._tokens(tokens),ttl=ttl)
        return None if rows is None else {n:rows[k] for n,k in keys.items()}

    async def release_many(self,tokens):
        return await self.store.release_many(self._tokens(tokens))

    async def release_owned_many(self,tokens):
        keys=self._keys(list(self.store._tokens(tokens)))
        rows=await self.store.release_owned_many(self._tokens(tokens))
        return tuple(n for n,k in keys.items() if k in rows)

    async def require_owned(self,tokens):
        return await self.store.require_owned(self._tokens(tokens))

    async def inspect_many(self,names):
        keys=self._keys(names)
        rows=await self.store.inspect_many(tuple(keys.values()))
        return {n:rows[k] for n,k in keys.items()}

    @asynccontextmanager
    async def scope(self,names,*,ttl=60,wait_timeout=None):
        keys=self._keys(names)
        async with self.store.scope(tuple(keys.values()),ttl=ttl,wait_timeout=wait_timeout) as rows:
            yield {n:rows[k] for n,k in keys.items()}

    async def scope_report(self,names):
        rows=await self.inspect_many(names)
        return {"held":tuple(n for n,v in rows.items() if v["held"]),
                "available":tuple(n for n,v in rows.items() if not v["held"]),
                "remaining":{n:v["remaining"] for n,v in rows.items()}}

    async def wait(self,name,**options):
        rows=await self.wait_many([name],**options)
        return None if rows is None else rows[name]

    async def renew(self,name,token,*,ttl=60):
        rows=await self.renew_many({name:token},ttl=ttl)
        return None if rows is None else rows[name]

    async def release(self,name,token):
        return await self.release_many({name:token})

    async def inspect(self,name):
        return (await self.inspect_many([name]))[name]

    @asynccontextmanager
    async def hold(self,name,**options):
        async with self.scope([name],**options) as rows:
            yield rows[name]
