from sqlalchemy import func
"""Shared database services. Deploy on a shared PostgreSQL database in production."""
from .watcher_hooks import observed, run_scheduled
import json, time, secrets
from sqlalchemy import String, Text, Integer, select, delete, update
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model

def _cache_mutation_count(session, statement):
    result=session.execute(statement)
    try:return result.rowcount
    finally:result.close()


class CacheEntry(Model):
    __tablename__ = 'pyweb_cache'
    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    expires: Mapped[int] = mapped_column(Integer, index=True)

class Lease(Model):
    __tablename__ = 'pyweb_leases'
    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64))
    expires: Mapped[int] = mapped_column(Integer, index=True)

class Broadcast(Model):
    __tablename__ = 'pyweb_broadcasts'
    id: Mapped[int] = mapped_column(primary_key=True)
    channel: Mapped[str] = mapped_column(String(160), index=True)
    payload: Mapped[str] = mapped_column(Text)
    created: Mapped[int] = mapped_column(Integer, index=True)

class DatabaseCache:
    def __init__(self, db, namespace='default'):
        if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or ":" in namespace or any(ord(c)<32 or ord(c)==127 for c in namespace):
            raise ValueError("Invalid cache namespace")
        self.db, self.namespace = db, namespace
    def _key(self, key):
        if not isinstance(key,str) or not key or any(ord(c)<32 or ord(c)==127 for c in key):
            raise ValueError("Invalid cache key")
        key = self.namespace + ':' + key
        if len(key)>255: raise ValueError('Cache key too long')
        return key
    @observed('cache','put')
    def put(self,key,value,ttl=60):
        self._key(key)
        self.put_many({key:value},ttl)
    def add(self,key,value,ttl=60):
        """Insert only when the shared entry is absent or expired."""
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        key=self._key(key)
        now=int(time.time())
        data={"value":json.dumps(value,allow_nan=False),"expires":now+ttl}
        try:
            with self.db.transaction() as s:
                if _cache_mutation_count(s, update(CacheEntry).where(CacheEntry.key==key,CacheEntry.expires<=now).values(**data)):return True
                if s.get(CacheEntry,key) is not None:return False
                s.add(CacheEntry(key=key,**data))
                s.flush()
            return True
        except IntegrityError:
            return False

    @observed('cache','get')
    def get(self,key,default=None):
        with self.db.transaction() as s:
            row=s.get(CacheEntry,self._key(key))
            return json.loads(row.value) if row and row.expires>time.time() else default
    def has(self,key):
        """Check for an unexpired entry without reading its JSON value."""
        now=time.time()
        with self.db.transaction() as session:
            stmt=select(CacheEntry.key).where(CacheEntry.key==self._key(key),CacheEntry.expires>now)
            return session.scalar(select(stmt.exists())) is True

    def get_many(self,keys,default=None):
        """Read selected live cache entries in one database query."""
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(key,str) or not key for key in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid cache key selection")
        qualified={key:self._key(key) for key in keys}
        if not qualified:return {}
        cutoff=int(time.time())
        with self.db.transaction() as s:
            rows=dict(s.execute(select(CacheEntry.key,CacheEntry.value).where(CacheEntry.key.in_(qualified.values()),CacheEntry.expires>cutoff)).all())
        return {key:json.loads(rows[full]) if full in rows else default for key,full in qualified.items()}

    def pull(self,key,default=None):
        """Read and delete an active entry atomically."""
        return self.pull_many([key],default)[key]

    @observed('cache','forget')
    def forget(self,key):
        with self.db.transaction() as s: s.execute(delete(CacheEntry).where(CacheEntry.key==self._key(key)))
    def forget_many(self,keys):
        """Delete a bounded selection in one namespace-scoped transaction."""
        if not isinstance(keys,(tuple,list)) or len(keys)>500 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid cache key selection")
        qualified=[self._key(key) for key in keys]
        if not qualified:return 0
        with self.db.transaction() as session:
            return _cache_mutation_count(session, delete(CacheEntry).where(CacheEntry.key.in_(qualified)))

    def ttl(self,key):
        """Return remaining seconds without loading the cached payload."""
        qualified=self._key(key)
        with self.db.transaction() as session:
            expires=session.scalar(select(CacheEntry.expires).where(CacheEntry.key==qualified))
        if expires is None:return None
        remaining=expires-time.time()
        return remaining if remaining>0 else None

    def touch(self,key,ttl=60):
        """Renew a live shared cache entry without changing its contents."""
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        qualified=self._key(key)
        now=int(time.time())
        with self.db.transaction() as session:
            return _cache_mutation_count(session, update(CacheEntry).where(CacheEntry.key==qualified,CacheEntry.expires>now).values(expires=now+ttl))==1

    def _selection(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>500 or any(not isinstance(k,str) for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid cache selection")
        return {key:self._key(key) for key in keys}

    def replace(self,key,value):
        qualified=self._key(key)
        raw=json.dumps(value,allow_nan=False)
        with self.db.transaction() as s:
            return _cache_mutation_count(s, update(CacheEntry).where(CacheEntry.key==qualified,CacheEntry.expires>int(time.time())).values(value=raw))==1

    def has_many(self,keys):
        qualified=self._selection(keys)
        if not qualified:return {}
        with self.db.transaction() as s:
            live=set(s.scalars(select(CacheEntry.key).where(CacheEntry.key.in_(qualified.values()),CacheEntry.expires>int(time.time()))))
        return {key:full in live for key,full in qualified.items()}

    def ttl_many(self,keys):
        qualified=self._selection(keys)
        if not qualified:return {}
        now=time.time()
        with self.db.transaction() as s:
            rows=dict(s.execute(select(CacheEntry.key,CacheEntry.expires).where(CacheEntry.key.in_(qualified.values()),CacheEntry.expires>now)).all())
        return {key:rows[full]-now if full in rows else None for key,full in qualified.items()}

    def touch_many(self,keys,ttl=60):
        qualified=self._selection(keys)
        if type(ttl) is not int or not 1<=ttl<=31536000:raise ValueError("Invalid TTL")
        if not qualified:return 0
        now=int(time.time())
        with self.db.transaction() as s:
            return _cache_mutation_count(s, update(CacheEntry).where(CacheEntry.key.in_(qualified.values()),CacheEntry.expires>now).values(expires=now+ttl))

    def active_count(self):
        prefix=self.namespace+":"
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(CacheEntry).where(func.substr(CacheEntry.key,1,len(prefix))==prefix,CacheEntry.expires>time.time()))

    def expired_count(self):
        prefix=self.namespace+":"
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(CacheEntry).where(func.substr(CacheEntry.key,1,len(prefix))==prefix,CacheEntry.expires<=time.time()))

    def _keys_page(self,*,expired,after=None,limit=100):
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid cache page size")
        prefix=self.namespace+":"
        now=time.time()
        expiry=CacheEntry.expires<=now if expired else CacheEntry.expires>now
        stmt=select(CacheEntry.key).where(func.substr(CacheEntry.key,1,len(prefix))==prefix,expiry)
        if after is not None:stmt=stmt.where(CacheEntry.key>self._key(after))
        with self.db.transaction() as s:
            rows=list(s.scalars(stmt.order_by(CacheEntry.key).limit(limit+1)))
        keys=[key[len(prefix):] for key in rows[:limit]]
        return {"keys":keys,"next_cursor":keys[-1] if len(rows)>limit else None}

    def active_keys_page(self,*,after=None,limit=100):
        return self._keys_page(expired=False,after=after,limit=limit)

    def expired_keys_page(self,*,after=None,limit=100):
        return self._keys_page(expired=True,after=after,limit=limit)

    def missing_keys(self,keys):
        return [key for key,present in self.has_many(keys).items() if not present]

    def present_keys(self,keys):
        return [key for key,present in self.has_many(keys).items() if present]

    def clear(self):
        """Remove all entries in this cache namespace, not other namespaces."""
        with self.db.transaction() as session:
            prefix=self.namespace+":"
            return _cache_mutation_count(session, delete(CacheEntry).where(func.substr(CacheEntry.key,1,len(prefix))==prefix))

    def prune_namespace(self,*,limit=500):
        """Prune expired rows in this namespace with a bounded selection."""
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid prune limit")
        if not isinstance(self.namespace,str) or not self.namespace or ":" in self.namespace:
            raise ValueError("Expected an unambiguous namespace")
        cutoff=int(time.time())
        scope=func.substr(CacheEntry.key,1,len(self.namespace+":"))==self.namespace+":"
        with self.db.transaction() as s:
            keys=list(s.scalars(select(CacheEntry.key).where(scope,CacheEntry.expires<=cutoff).order_by(CacheEntry.key).limit(limit+1)))
            if not keys:return {"removed":0,"more":False}
            removed=_cache_mutation_count(s, delete(CacheEntry).where(scope,CacheEntry.key.in_(keys[:limit]),CacheEntry.expires<=cutoff))
            return {"removed":removed,"more":len(keys)>limit}

    @observed('cache','prune')
    def prune(self):
        with self.db.transaction() as s: return _cache_mutation_count(s, delete(CacheEntry).where(CacheEntry.expires<=int(time.time())))


    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or len(values)>500 or type(ttl) is not int or not 1<=ttl<=31536000:
            raise ValueError("Invalid cache batch")
        keys=self._selection(list(values))
        expires=int(time.time())+ttl
        prepared={keys[k]:json.dumps(v,allow_nan=False) for k,v in values.items()}
        if not prepared:return 0
        with self.db.transaction() as s:
            dialect=s.get_bind().dialect.name
            rows=[{"key":key,"value":value,"expires":expires} for key,value in sorted(prepared.items())]
            if dialect in ("sqlite","postgresql","mysql","mariadb"):
                from .orm_tools import upsert
                upsert(s,CacheEntry,rows,update_fields=("value","expires"))
            else:
                for row in rows:s.merge(CacheEntry(**row))
        return len(prepared)

    def get_or_fail(self,key):
        marker=object()
        value=self.get(key,marker)
        if value is marker:
            raise KeyError(key)
        return value

    def pull_many(self,keys,default=None):
        qualified=self._selection(keys)
        if not qualified:return {}
        with self.db.transaction() as s:
            from sqlalchemy import and_
            condition=and_(CacheEntry.key.in_(qualified.values()),CacheEntry.expires>int(time.time()))
            dialect=s.get_bind().dialect
            if dialect.delete_returning:
                result=s.execute(delete(CacheEntry).where(condition).returning(CacheEntry.key,CacheEntry.value))
                try:rows=dict(result.all())
                finally:result.close()
            else:
                if dialect.name not in ("mysql","mariadb"):raise ValueError("Unsupported atomic cache pull dialect")
                result=s.execute(select(CacheEntry.key,CacheEntry.value).where(condition).order_by(CacheEntry.key).with_for_update())
                try:rows=dict(result.all())
                finally:result.close()
                if rows:
                    count=_cache_mutation_count(s,delete(CacheEntry).where(CacheEntry.key.in_(rows)))
                    if count!=len(rows):raise RuntimeError("Unexpected cache pull count")
            return {k:json.loads(rows[full]) if full in rows else default for k,full in qualified.items()}

    def replace_many(self,values):
        if not isinstance(values,dict) or len(values)>500:
            raise ValueError("Invalid cache batch")
        keys=self._selection(list(values))
        encoded={k:json.dumps(v,allow_nan=False) for k,v in values.items()}
        now=int(time.time())
        with self.db.transaction() as s:
            return {k:_cache_mutation_count(s, update(CacheEntry).where(CacheEntry.key==keys[k],CacheEntry.expires>now).values(value=encoded[k]))==1 for k in sorted(keys)}

    def compare_and_swap(self,key,expected,value):
        qualified=self._key(key)
        old=json.dumps(expected,allow_nan=False)
        new=json.dumps(value,allow_nan=False)
        with self.db.transaction() as s:
            return _cache_mutation_count(s, update(CacheEntry).where(CacheEntry.key==qualified,CacheEntry.value==old,CacheEntry.expires>int(time.time())).values(value=new))==1

    def compare_and_delete(self,key,expected):
        qualified=self._key(key)
        old=json.dumps(expected,allow_nan=False)
        with self.db.transaction() as s:
            return _cache_mutation_count(s, delete(CacheEntry).where(CacheEntry.key==qualified,CacheEntry.value==old,CacheEntry.expires>int(time.time())))==1

    def compare_and_swap_many(self,changes):
        if not isinstance(changes,dict) or len(changes)>500 or any(not isinstance(p,(list,tuple)) or len(p)!=2 for p in changes.values()):
            raise ValueError("Invalid cache changes")
        keys=self._selection(list(changes))
        encoded={k:tuple(json.dumps(v,allow_nan=False) for v in p) for k,p in changes.items()}
        now=int(time.time())
        try:
            with self.db.transaction() as s:
                for key in sorted(keys):
                    old,new=encoded[key]
                    if _cache_mutation_count(s, update(CacheEntry).where(CacheEntry.key==keys[key],CacheEntry.value==old,CacheEntry.expires>now).values(value=new))!=1:
                        raise _LeaseUnavailable()
            return True
        except _LeaseUnavailable:
            return False

    def namespace_view(self,namespace):
        return DatabaseCache(self.db,namespace)

    def expiration_snapshot(self,keys):
        qualified=self._selection(keys)
        with self.db.transaction() as s:
            rows=dict(s.execute(select(CacheEntry.key,CacheEntry.expires).where(CacheEntry.key.in_(qualified.values()),CacheEntry.expires>int(time.time()))).all())
        return {k:rows.get(full) for k,full in qualified.items()}

    def clear_prefix(self,prefix):
        full=self._key(prefix)
        with self.db.transaction() as s:
            return _cache_mutation_count(s, delete(CacheEntry).where(func.substr(CacheEntry.key,1,len(full))==full))


def _lease_mutation_count(session, statement):
    result=session.execute(statement)
    try:return result.rowcount
    finally:result.close()


class Leases:
    def __init__(self, db): self.db=db
    def acquire(self,key,ttl):
        if not isinstance(key,str) or not 1<=len(key)<=255 or type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError('Invalid lease')
        owner=secrets.token_hex(24); now=int(time.time())
        try:
            with self.db.transaction() as s:
                if _lease_mutation_count(s, update(Lease).where(Lease.key==key,Lease.expires<=now).values(owner=owner,expires=now+ttl)): return owner
                if s.get(Lease,key): return None
                s.add(Lease(key=key,owner=owner,expires=now+ttl))
            return owner
        except IntegrityError: return None
    def owns(self,key,owner):
        """Inspect a lease without extending its lifetime."""
        if not isinstance(key,str) or not 1<=len(key)<=255 or not isinstance(owner,str) or not 1<=len(owner)<=64:
            raise ValueError("Invalid lease identity")
        with self.db.transaction() as s:
            return s.scalar(select(Lease.key).where(Lease.key==key,Lease.owner==owner,Lease.expires>int(time.time()))) is not None

    def ttl(self,key,owner):
        """Inspect an owner's live lease without renewing it."""
        if not isinstance(key,str) or not 1<=len(key)<=255 or not isinstance(owner,str) or not 1<=len(owner)<=64:
            raise ValueError("Invalid lease identity")
        with self.db.transaction() as session:
            expires=session.scalar(select(Lease.expires).where(Lease.key==key,Lease.owner==owner))
        if expires is None:return None
        remaining=expires-time.time()
        return remaining if remaining>0 else None

    def renew(self,key,owner,ttl):
        """Extend an active lease only when its current owner still holds it."""
        if not isinstance(key,str) or not 1<=len(key)<=255 or not isinstance(owner,str) or not owner or type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError("Invalid lease renewal")
        now=int(time.time())
        with self.db.transaction() as s:
            return _lease_mutation_count(s, update(Lease).where(Lease.key==key,Lease.owner==owner,Lease.expires>now)
                .values(expires=now+ttl))==1

    def release(self,key,owner):
        with self.db.transaction() as s: return bool(_lease_mutation_count(s, delete(Lease).where(Lease.key==key,Lease.owner==owner)))
    def prune(self):
        with self.db.transaction() as s: return _lease_mutation_count(s, delete(Lease).where(Lease.expires<=int(time.time())))

    def locked(self,key):
        if not isinstance(key,str) or not 1<=len(key)<=255: raise ValueError('Invalid lease key')
        with self.db.transaction() as s: return s.scalar(select(Lease.key).where(Lease.key==key,Lease.expires>int(time.time()))) is not None

    def locked_many(self,keys):
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not 1<=len(k)<=255 for k in keys) or len(set(keys))!=len(keys): raise ValueError('Invalid lease selection')
        if not keys:return {}
        with self.db.transaction() as s:
            result=s.scalars(select(Lease.key).where(Lease.key.in_(keys),Lease.expires>int(time.time())))
            try:rows=set(result)
            finally:result.close()
        return {k:k in rows for k in keys}

    def active_count(self):
        from sqlalchemy import func
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Lease).where(Lease.expires>int(time.time())))

    def expired_count(self):
        from sqlalchemy import func
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Lease).where(Lease.expires<=int(time.time())))

    def remaining(self,key):
        if not isinstance(key,str) or not 1<=len(key)<=255: raise ValueError('Invalid lease key')
        with self.db.transaction() as s: expires=s.scalar(select(Lease.expires).where(Lease.key==key))
        return max(0,expires-int(time.time())) if expires is not None else 0

    def acquire_many(self,keys,ttl):
        if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100 or any(not isinstance(k,str) or not 1<=len(k)<=255 for k in keys) or len(set(keys))!=len(keys) or type(ttl) is not int or not 1<=ttl<=86400: raise ValueError('Invalid leases')
        from sqlalchemy.exc import IntegrityError
        now=int(time.time());owners={k:secrets.token_hex(24) for k in keys}
        try:
            with self.db.transaction() as s:
                for key in sorted(keys):
                    if _lease_mutation_count(s, update(Lease).where(Lease.key==key,Lease.expires<=now).values(owner=owners[key],expires=now+ttl)): continue
                    if s.get(Lease,key) is not None: raise _LeaseUnavailable()
                    s.add(Lease(key=key,owner=owners[key],expires=now+ttl));s.flush()
        except (IntegrityError,_LeaseUnavailable): return None
        return owners

    def release_many(self,owners):
        if not isinstance(owners,dict) or len(owners)>100 or any(not isinstance(k,str) or not 1<=len(k)<=255 or not isinstance(o,str) or not 1<=len(o)<=64 for k,o in owners.items()): raise ValueError('Invalid lease identities')
        owners=dict(owners)
        if not owners:return 0
        with self.db.transaction() as s: return sum(_lease_mutation_count(s, delete(Lease).where(Lease.key==k,Lease.owner==owners[k])) for k in sorted(owners))

    def renew_many(self,owners,ttl):
        if not isinstance(owners,dict) or len(owners)>100 or any(not isinstance(k,str) or not 1<=len(k)<=255 or not isinstance(o,str) or not 1<=len(o)<=64 for k,o in owners.items()) or type(ttl) is not int or not 1<=ttl<=86400: raise ValueError('Invalid lease renewal')
        owners=dict(owners)
        if not owners:return {}
        with self.db.transaction() as s:
            now=int(time.time())
            result={k:_lease_mutation_count(s,update(Lease).where(Lease.key==k,Lease.owner==owners[k],Lease.expires>now).values(expires=now+ttl))==1 for k in sorted(owners)}
            return {k:result[k] for k in owners}

    def prune_batch(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid prune limit')
        now=int(time.time())
        with self.db.transaction() as s:
            keys=select(Lease.key).where(Lease.expires<=now).order_by(Lease.key).limit(limit)
            return _lease_mutation_count(s, delete(Lease).where(Lease.key.in_(keys),Lease.expires<=now))

    def run_if_acquired(self,key,ttl,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        owner=self.acquire(key,ttl)
        if owner is None: return False,None
        try: return True,sync_call(callback,owner)
        finally: self.release(key,owner)



    def owns_many(self,owners):
        if not isinstance(owners,dict) or len(owners)>100 or any(not isinstance(k,str) or not 1<=len(k)<=255 or not isinstance(o,str) or not 1<=len(o)<=64 for k,o in owners.items()):
            raise ValueError("Invalid lease identities")
        from sqlalchemy import or_
        if not owners:
            return {}
        with self.db.transaction() as s:
            filters=[(Lease.key==k)&(Lease.owner==o) for k,o in owners.items()]
            found=set(s.scalars(select(Lease.key).where(Lease.expires>int(time.time()),or_(*filters))))
        return {k:k in found for k in owners}

    def owned_remaining_many(self,owners):
        """Return live owned lease TTLs or None for lost ownership."""
        if not isinstance(owners,dict) or len(owners)>100 or any(
            not isinstance(k,str) or not 1<=len(k)<=255 or not isinstance(o,str) or not 1<=len(o)<=64
            for k,o in owners.items()):
            raise ValueError("Invalid lease identities")
        if not owners:return {}
        from sqlalchemy import or_
        owners=dict(owners)
        with self.db.transaction() as session:
            now=int(time.time())
            filters=[(Lease.key==k)&(Lease.owner==o) for k,o in owners.items()]
            result=session.execute(select(Lease.key,Lease.expires).where(Lease.expires>now,or_(*filters)))
            try:rows=dict(result.all())
            finally:result.close()
        return {key:rows[key]-now if key in rows else None for key in owners}

    def require_owner(self,key,owner):
        if not self.owns(key,owner):
            raise PermissionError("Lease ownership lost")
        return True

    def lease_snapshot(self,keys):
        """Inspect lease states and remaining seconds without returning owner tokens."""
        if not isinstance(keys,(list,tuple)) or len(keys)>100 or any(not isinstance(k,str) or not 1<=len(k)<=255 for k in keys) or len(set(keys))!=len(keys):
            raise ValueError("Invalid lease selection")
        if not keys:return {}
        with self.db.transaction() as s:
            now=int(time.time())
            result=s.execute(select(Lease.key,Lease.expires).where(Lease.key.in_(keys)))
            try:rows=dict(result.all())
            finally:result.close()
        return {key:{"state":"missing" if key not in rows else "held" if rows[key]>now else "expired",
                     "remaining":max(0,rows.get(key,now)-now)} for key in keys}

    def remaining_many(self,keys):
        return {key:row["remaining"] for key,row in self.lease_snapshot(keys).items()}

    def free_keys(self,keys):
        return tuple(k for k,locked in self.locked_many(keys).items() if not locked)

    def held_keys(self,keys):
        return tuple(k for k,locked in self.locked_many(keys).items() if locked)

    def active_page(self,*,after="",limit=100):
        if not isinstance(after,str) or len(after)>255 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid lease page")
        with self.db.transaction() as s:
            rows=s.execute(select(Lease.key,Lease.expires).where(Lease.key>after,Lease.expires>int(time.time())).order_by(Lease.key).limit(limit+1)).all()
        return {"items":{k:e for k,e in rows[:limit]},"next_cursor":rows[limit-1][0] if len(rows)>limit else None}

    def holding(self,key,ttl):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            owner=self.acquire(key,ttl)
            if owner is None:
                raise RuntimeError("Lease unavailable")
            try:
                yield owner
            finally:
                self.release(key,owner)
        return scope()

    def holding_many(self,keys,ttl):
        from contextlib import contextmanager
        @contextmanager
        def scope():
            owners=self.acquire_many(keys,ttl)
            if owners is None:
                raise RuntimeError("Lease unavailable")
            try:
                yield dict(owners)
            finally:
                self.release_many(owners)
        return scope()

    def run_if_all_acquired(self,keys,ttl,callback):
        from .orm_tools import sync_call
        if not callable(callback):
            raise TypeError("Expected callback")
        owners=self.acquire_many(keys,ttl)
        if owners is None:
            return False,None
        try:
            return True,sync_call(callback,dict(owners))
        finally:
            self.release_many(owners)

    def release_all(self,owners):
        """Release the entire selection atomically or leave every lease unchanged."""
        if not isinstance(owners,dict) or not 1<=len(owners)<=100 or any(
            not isinstance(k,str) or not 1<=len(k)<=255 or not isinstance(o,str) or not 1<=len(o)<=64
            for k,o in owners.items()):
            raise ValueError("Invalid lease identities")
        owners=dict(owners)
        try:
            with self.db.transaction() as session:
                for key in sorted(owners):
                    stmt=delete(Lease).where(Lease.key==key,Lease.owner==owners[key])
                    if _lease_mutation_count(session,stmt)!=1:raise _LeaseUnavailable()
            return True
        except _LeaseUnavailable:
            return False

    def renew_all_for(self,renewals):
        """Atomically renew owned leases using independent durations."""
        if not isinstance(renewals,dict) or not 1<=len(renewals)<=100:
            raise ValueError("Invalid lease renewal")
        prepared={}
        for key,pair in renewals.items():
            if not isinstance(key,str) or not 1<=len(key)<=255 or not isinstance(pair,(tuple,list)) or len(pair)!=2:
                raise ValueError("Invalid lease renewal")
            owner,ttl=pair
            if not isinstance(owner,str) or not 1<=len(owner)<=64 or type(ttl) is not int or not 1<=ttl<=86400:
                raise ValueError("Invalid lease renewal")
            prepared[key]=(owner,ttl)
        now=int(time.time())
        try:
            with self.db.transaction() as session:
                for key in sorted(prepared):
                    owner,ttl=prepared[key]
                    stmt=update(Lease).where(Lease.key==key,Lease.owner==owner,Lease.expires>now).values(expires=now+ttl)
                    if _lease_mutation_count(session,stmt)!=1:raise _LeaseUnavailable()
            return True
        except _LeaseUnavailable:
            return False

    def renew_all(self,owners,ttl):
        if not isinstance(owners,dict) or not 1<=len(owners)<=100 or any(not isinstance(k,str) or not 1<=len(k)<=255 or not isinstance(o,str) or not 1<=len(o)<=64 for k,o in owners.items()) or type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError("Invalid lease renewal")
        now=int(time.time())
        try:
            with self.db.transaction() as s:
                for key in sorted(owners):
                    stmt=update(Lease).where(Lease.key==key,Lease.owner==owners[key],Lease.expires>now).values(expires=now+ttl)
                    if _lease_mutation_count(s,stmt)!=1:
                        raise _LeaseUnavailable()
            return True
        except _LeaseUnavailable:
            return False


class _LeaseUnavailable(Exception):
    pass

class DistributedScheduler:
    """At most one claim per time slot; missed slots are not replayed. Jobs must be idempotent."""
    def __init__(self, db): self.leases=Leases(db); self.jobs={}
    def every(self, name, seconds, callback):
        if type(seconds) is not int or not 1<=seconds<=43200 or not isinstance(name,str) or not name.strip() or len(name)>180 or name in self.jobs or not callable(callback):
            raise ValueError('Invalid schedule')
        self.jobs[name]=(seconds,callback)
    def forget(self,name):
        if not isinstance(name,str) or not name:raise ValueError("Invalid schedule name")
        return self.jobs.pop(name,None) is not None

    def tick(self,now=None):
        now=int(time.time()) if now is None else int(now); ran=[]
        for name,(seconds,callback) in tuple(self.jobs.items()):
            if self.jobs.get(name)!=(seconds,callback):continue
            slot=now//seconds
            if self.leases.acquire(f'schedule:{name}:{slot}',max(60,seconds*2)):
                run_scheduled(self,callback); ran.append(name)
        return ran
    def work(self):
        while True: self.tick(); time.sleep(1)

    def names(self):
        return tuple(self.jobs)

    def has(self,name):
        return isinstance(name,str) and name in self.jobs

    def interval(self,name):
        return self.jobs[name][0]

    def catalog(self):
        return {name:{'seconds':seconds} for name,(seconds,_) in self.jobs.items()}

    def register_if_missing(self,name,seconds,callback):
        if self.has(name): return False
        self.every(name,seconds,callback)
        return True

    def reschedule(self,name,seconds):
        if type(seconds) is not int or not 1<=seconds<=43200: raise ValueError('Invalid interval')
        _,callback=self.jobs[name]
        self.jobs[name]=(seconds,callback)

    def clear(self):
        count=len(self.jobs)
        self.jobs.clear()
        return count

    def slot(self,name,now):
        if type(now) is not int or now<0: raise ValueError('Invalid clock')
        return now//self.interval(name)

    def next_slot(self,name,now):
        return (self.slot(name,now)+1)*self.interval(name)

    def forget_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names): raise ValueError('Invalid selection')
        return sum(self.forget(n) for n in names)


    def register_many(self,jobs):
        if not isinstance(jobs,dict) or not 1<=len(jobs)<=100:
            raise ValueError("Invalid schedule batch")
        for name,spec in jobs.items():
            if not isinstance(name,str) or not name.strip() or len(name)>180 or name in self.jobs or not isinstance(spec,(tuple,list)) or len(spec)!=2 or type(spec[0]) is not int or not 1<=spec[0]<=43200 or not callable(spec[1]):
                raise ValueError("Invalid schedule")
        for name,(seconds,callback) in jobs.items():
            self.every(name,seconds,callback)
        return self

    def require_names(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):
            raise ValueError("Invalid schedule selection")
        if any(not self.has(n) for n in names):
            raise LookupError("Unknown schedule")
        return tuple(names)

    def names_under(self,prefix):
        if not isinstance(prefix,str) or not prefix:
            raise ValueError("Invalid prefix")
        return tuple(n for n in self.names() if n.startswith(prefix))

    def every_minutes(self,name,minutes,callback):
        if type(minutes) is not int or not 1<=minutes<=720:
            raise ValueError("Invalid minute interval")
        self.every(name,minutes*60,callback)
        return self

    def every_hours(self,name,hours,callback):
        if type(hours) is not int or not 1<=hours<=12:
            raise ValueError("Invalid hour interval")
        self.every(name,hours*3600,callback)
        return self

    def slots(self,names,now):
        return {n:self.slot(n,now) for n in self.require_names(names)}

    def next_slots(self,names,now):
        return {n:self.next_slot(n,now) for n in self.require_names(names)}

    def claim_key(self,name,now):
        return f"schedule:{name}:{self.slot(name,now)}"

    def tick_selected(self,names,*,now=None):
        now=int(time.time()) if now is None else now
        if type(now) is not int or now<0:
            raise ValueError("Invalid clock")
        selected=self.require_names(names)
        ran=[]
        for name in selected:
            entry=self.jobs.get(name)
            if entry is None:
                continue
            seconds,callback=entry
            if self.leases.acquire(f"schedule:{name}:{now//seconds}",max(60,seconds*2)):
                run_scheduled(self,callback)
                ran.append(name)
        return ran

    def tick_prefix(self,prefix,*,now=None):
        names=self.names_under(prefix)
        if not names:
            return []
        if len(names)>100:
            raise ValueError("Schedule budget exceeded")
        return self.tick_selected(list(names),now=now)


class BroadcastBus:
    """Durable polling transport, not Redis pub/sub. Application must authorize channels."""
    def __init__(self,db): self.db=db

    @staticmethod
    def _decode_payload(raw):
        from .json_serialization import strict_loads
        return strict_loads(raw,max_bytes=65536)
    def publish(self,channel,payload):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError('Invalid channel')
        data=json.dumps(payload,allow_nan=False,ensure_ascii=False)
        if len(data.encode())>65536: raise ValueError('Payload too large')
        from .json_serialization import strict_loads
        strict_loads(data,max_bytes=65536)
        with self.db.transaction() as s: return Broadcast.create(s,channel=channel,payload=data,created=int(time.time())).id
    def poll(self,channel,after=0,limit=100):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError('Invalid channel')
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid cursor')
        with self.db.transaction() as s:
            rows=s.scalars(select(Broadcast).where(Broadcast.channel==channel,Broadcast.id>after).order_by(Broadcast.id).limit(limit))
            try:return [{'id':r.id,'payload':self._decode_payload(r.payload)} for r in rows]
            finally:rows.close()
    def prune(self, retention_seconds=86400):
        if type(retention_seconds) is not int or not 1<=retention_seconds<=31536000: raise ValueError('Invalid retention')
        with self.db.transaction() as s: return s.execute(delete(Broadcast).where(Broadcast.created<int(time.time())-retention_seconds)).rowcount

    def channel_count(self,channel):
        from sqlalchemy import func
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel): raise ValueError('Invalid channel')
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(Broadcast).where(Broadcast.channel==channel))

    def latest_id(self,channel):
        from sqlalchemy import func
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel): raise ValueError('Invalid channel')
        with self.db.transaction() as s: return s.scalar(select(func.max(Broadcast.id)).where(Broadcast.channel==channel))

    def earliest_id(self,channel):
        from sqlalchemy import func
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel): raise ValueError('Invalid channel')
        with self.db.transaction() as s: return s.scalar(select(func.min(Broadcast.id)).where(Broadcast.channel==channel))

    def has_after(self,channel,after=0):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel):raise ValueError("Invalid channel")
        if type(after) is not int or not 0<=after<2**63:raise ValueError("Invalid cursor")
        with self.db.transaction() as session:
            stmt=select(Broadcast.id).where(Broadcast.channel==channel,Broadcast.id>after)
            return bool(session.scalar(select(stmt.exists())))

    def poll_page(self,channel,after=0,limit=20):
        if type(limit) is not int or not 1<=limit<=99: raise ValueError('Invalid page limit')
        rows=self.poll(channel,after=after,limit=limit+1)
        page=rows[:limit]
        return {'data':page,'next_cursor':page[-1]['id'] if len(rows)>limit else None}

    def publish_many(self,channel,payloads):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(c)<32 or ord(c)==127 for c in channel) or not isinstance(payloads,(tuple,list)) or not 1<=len(payloads)<=100: raise ValueError('Invalid broadcast batch')
        from .json_serialization import strict_loads
        rows=[]
        total=0
        for payload in payloads:
            row=json.dumps(payload,allow_nan=False,ensure_ascii=False)
            size=len(row.encode("utf-8"))
            total+=size
            if size>65536 or total>1048576:raise ValueError("Broadcast batch exceeds budget")
            strict_loads(row,max_bytes=65536)
            rows.append(row)
        with self.db.transaction() as s: return tuple(Broadcast.create(s,channel=channel,payload=row,created=int(time.time())).id for row in rows)

    def poll_latest(self,channel,*,limit=20):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel) or type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid channel or limit')
        with self.db.transaction() as s:
            rows=s.scalars(select(Broadcast).where(Broadcast.channel==channel).order_by(Broadcast.id.desc()).limit(limit))
            try:return [{'id':r.id,'payload':self._decode_payload(r.payload)} for r in reversed(list(rows))]
            finally:rows.close()

    def channel_counts(self,channels):
        from sqlalchemy import func
        if not isinstance(channels,(tuple,list)) or len(channels)>100 or any(not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in c) for c in channels) or len(set(channels))!=len(channels): raise ValueError('Invalid channel selection')
        if not channels:return {}
        with self.db.transaction() as s:
            result=s.execute(select(Broadcast.channel,func.count()).where(Broadcast.channel.in_(channels)).group_by(Broadcast.channel))
            try:rows=dict(result.all())
            finally:result.close()
        return {c:rows.get(c,0) for c in channels}

    def channel_metadata(self,channels):
        """Return counts and replay boundaries without loading message payloads."""
        if not isinstance(channels,(list,tuple)) or len(channels)>100 or any(
            not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in c)
            for c in channels) or len(set(channels))!=len(channels):
            raise ValueError("Invalid channel selection")
        if not channels:return {}
        with self.db.transaction() as session:
            stmt=select(Broadcast.channel,func.count(),func.min(Broadcast.id),func.max(Broadcast.id)).where(
                Broadcast.channel.in_(channels)).group_by(Broadcast.channel)
            result=session.execute(stmt)
            try:rows={channel:{"count":count,"earliest_id":first,"latest_id":last}
                      for channel,count,first,last in result}
            finally:result.close()
        return {channel:rows.get(channel,{"count":0,"earliest_id":None,"latest_id":None}) for channel in channels}

    def prune_channel_batch(self,channel,retention_seconds=86400,*,limit=500):
        """Prune a bounded channel batch without loading message payloads."""
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel):
            raise ValueError("Invalid channel")
        if type(retention_seconds) is not int or not 1<=retention_seconds<=31536000 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid retention budget")
        cutoff=int(time.time())-retention_seconds
        condition=(Broadcast.channel==channel)&(Broadcast.created<cutoff)
        with self.db.transaction() as session:
            result=session.scalars(select(Broadcast.id).where(condition).order_by(Broadcast.id).limit(limit+1))
            try:identities=list(result)
            finally:result.close()
            if not identities:return {"removed":0,"more":False}
            result=session.execute(delete(Broadcast).where(condition,Broadcast.id.in_(identities[:limit])))
            try:removed=result.rowcount
            finally:result.close()
            if not 0<=removed<=limit:raise RuntimeError("Invalid prune count")
            return {"removed":removed,"more":len(identities)>limit}

    def prune_channel(self,channel,retention_seconds=86400):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel) or type(retention_seconds) is not int or not 1<=retention_seconds<=31536000: raise ValueError('Invalid retention')
        with self.db.transaction() as s: return s.execute(delete(Broadcast).where(Broadcast.channel==channel,Broadcast.created<int(time.time())-retention_seconds)).rowcount

    def delete_through_batch(self,channel,cursor,*,limit=500):
        """Remove a bounded batch at or below the acknowledged channel cursor."""
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel):
            raise ValueError("Invalid channel")
        if type(cursor) is not int or not 1<=cursor<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid cursor budget")
        condition=(Broadcast.channel==channel)&(Broadcast.id<=cursor)
        with self.db.transaction() as session:
            result=session.scalars(select(Broadcast.id).where(condition).order_by(Broadcast.id).limit(limit+1))
            try:identities=list(result)
            finally:result.close()
            if not identities:return {"removed":0,"more":False}
            result=session.execute(delete(Broadcast).where(condition,Broadcast.id.in_(identities[:limit])))
            try:removed=result.rowcount
            finally:result.close()
            if not 0<=removed<=limit:raise RuntimeError("Invalid deletion count")
            return {"removed":removed,"more":len(identities)>limit}

    def delete_through(self,channel,cursor):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel) or type(cursor) is not int or not 1<=cursor<2**63: raise ValueError('Invalid cursor')
        with self.db.transaction() as s: return s.execute(delete(Broadcast).where(Broadcast.channel==channel,Broadcast.id<=cursor)).rowcount


    def publish_channels(self, messages):
        from collections.abc import Mapping
        if not isinstance(messages,Mapping) or not 1<=len(messages)<=100 or any(not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(x)<32 or ord(x)==127 for x in c) for c in messages):
            raise ValueError("Invalid channel mapping")
        from .json_serialization import strict_loads
        encoded={}
        total=0
        for channel,payload in messages.items():
            raw=json.dumps(payload,allow_nan=False,ensure_ascii=False)
            size=len(raw.encode("utf-8"))
            total+=size
            if size>65536 or total>1048576:raise ValueError("Payload budget exceeded")
            strict_loads(raw,max_bytes=65536)
            encoded[channel]=raw
        with self.db.transaction() as s:
            now=int(time.time())
            return {c:Broadcast.create(s,channel=c,payload=v,created=now).id for c,v in encoded.items()}

    def poll_channels(self,cursors,*,limit=20):
        from collections.abc import Mapping
        from sqlalchemy import or_
        if not isinstance(cursors,Mapping) or not 1<=len(cursors)<=100 or type(limit) is not int or not 1<=limit<=100 or any(not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(x)<32 or ord(x)==127 for x in c) or type(i) is not int or not 0<=i<2**63 for c,i in cursors.items()):
            raise ValueError("Invalid channel cursors")
        filters=[(Broadcast.channel==c)&(Broadcast.id>i) for c,i in cursors.items()]
        with self.db.transaction() as s:
            rows=s.scalars(select(Broadcast).where(or_(*filters)).order_by(Broadcast.id).limit(limit))
            try:return [{"id":r.id,"channel":r.channel,"payload":self._decode_payload(r.payload)} for r in rows]
            finally:rows.close()

    def poll_channels_page(self,cursors,*,limit=20):
        if type(limit) is not int or not 1<=limit<=99:
            raise ValueError("Invalid page limit")
        rows=self.poll_channels(cursors,limit=limit+1)
        page=rows[:limit]
        next_cursors=dict(cursors)
        for row in page:
            next_cursors[row["channel"]]=row["id"]
        return {"data":page,"cursors":next_cursors,"has_more":len(rows)>limit}

    def count_after(self,channel,after=0):
        from sqlalchemy import func
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel) or type(after) is not int or not 0<=after<2**63:
            raise ValueError("Invalid cursor")
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(Broadcast).where(Broadcast.channel==channel,Broadcast.id>after))

    def count_after_many(self,cursors):
        """Count messages after each channel's own cursor without decoding payloads."""
        from collections.abc import Mapping
        from sqlalchemy import or_
        if not isinstance(cursors,Mapping) or len(cursors)>100 or any(
            not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in c)
            or type(i) is not int or not 0<=i<2**63 for c,i in cursors.items()):
            raise ValueError("Invalid channel cursors")
        if not cursors:return {}
        filters=[(Broadcast.channel==c)&(Broadcast.id>i) for c,i in cursors.items()]
        with self.db.transaction() as session:
            stmt=select(Broadcast.channel,func.count()).where(or_(*filters)).group_by(Broadcast.channel)
            result=session.execute(stmt)
            try:counts=dict(result.all())
            finally:result.close()
        return {c:counts.get(c,0) for c in cursors}

    def get_message(self,channel,identity):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel) or type(identity) is not int or not 1<=identity<2**63:
            raise ValueError("Invalid message identity")
        with self.db.transaction() as s:
            row=s.scalar(select(Broadcast).where(Broadcast.channel==channel,Broadcast.id==identity))
            return None if row is None else {"id":row.id,"payload":self._decode_payload(row.payload),"created":row.created}

    def delete_message(self,channel,identity):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel) or type(identity) is not int or not 1<=identity<2**63:
            raise ValueError("Invalid message identity")
        with self.db.transaction() as s:
            return s.execute(delete(Broadcast).where(Broadcast.channel==channel,Broadcast.id==identity)).rowcount==1

    def latest_cursors(self,channels):
        from sqlalchemy import func
        if not isinstance(channels,(tuple,list)) or len(channels)>100 or any(not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in c) for c in channels) or len(set(channels))!=len(channels):
            raise ValueError("Invalid channels")
        with self.db.transaction() as s:
            rows=dict(s.execute(select(Broadcast.channel,func.max(Broadcast.id)).where(Broadcast.channel.in_(channels)).group_by(Broadcast.channel)).all())
        return {c:rows.get(c,0) for c in channels}

    def channel_bounds(self,channel):
        from sqlalchemy import func
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel):
            raise ValueError("Invalid channel")
        with self.db.transaction() as s:
            return tuple(s.execute(select(func.min(Broadcast.id),func.max(Broadcast.id)).where(Broadcast.channel==channel)).one())

    def clear_channel(self,channel):
        if not isinstance(channel,str) or not 1<=len(channel)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in channel):
            raise ValueError("Invalid channel")
        with self.db.transaction() as s:
            return s.execute(delete(Broadcast).where(Broadcast.channel==channel)).rowcount

    def delete_cursors(self,cursors):
        from collections.abc import Mapping
        if not isinstance(cursors,Mapping) or not 1<=len(cursors)<=100 or any(not isinstance(c,str) or not 1<=len(c)<=160 or any(ord(ch)<32 or ord(ch)==127 for ch in c) or type(i) is not int or not 1<=i<2**63 for c,i in cursors.items()):
            raise ValueError("Invalid cursors")
        with self.db.transaction() as s:
            return {c:s.execute(delete(Broadcast).where(Broadcast.channel==c,Broadcast.id<=i)).rowcount for c,i in cursors.items()}


def broadcast_router(bus,current_user,authorize):
    """Authenticated polling API. Explicitly authorize each requested channel."""
    from fastapi import APIRouter,Depends,HTTPException,Query
    router=APIRouter(prefix='/broadcast',tags=['broadcast'])
    @router.get('/{channel}')
    def poll(channel:str,after:int=Query(0,ge=0),limit:int=Query(100,ge=1,le=100),user=Depends(current_user)):
        if len(channel)>160 or authorize(user,channel) is not True: raise HTTPException(403,'Forbidden channel')
        return bus.poll(channel,after,limit)
    return router

class RateWindow(Model):
    __tablename__='pyweb_rate_windows'
    key:Mapped[str]=mapped_column(String(64),primary_key=True)
    hits:Mapped[int]=mapped_column(Integer)
    expires:Mapped[int]=mapped_column(Integer,index=True)

class SharedRateLimiter:
    """Atomic fixed-window SQL counter shared by application workers.
    Boundary bursts are possible; apply edge/proxy limits as well.
    """
    def __init__(self,db,limit=10,seconds=60,namespace='auth'):
        if type(limit) is not int or type(seconds) is not int or not 1<=limit<=100000 or not 1<=seconds<=86400: raise ValueError('Invalid rate limit')
        if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or any(ord(c)<32 or ord(c)==127 for c in namespace):raise ValueError("Invalid rate-limit namespace")
        self.db,self.limit,self.seconds,self.namespace=db,limit,seconds,namespace
    def _identifier(self,key,slot):
        import hashlib
        return hashlib.sha256(json.dumps([self.namespace,self.seconds,slot,key],separators=(',',':')).encode()).hexdigest()

    def retry_after(self,key=None):
        """Seconds until the current fixed window ends; accepts the admission key."""
        import math
        now=time.time()
        return max(1,math.ceil((int(now)//self.seconds+1)*self.seconds-now))

    def remaining(self,key):
        """Inspect the current fixed window without consuming permits."""
        slot=int(time.time())//self.seconds
        with self.db.transaction() as session:
            row=session.get(RateWindow,self._identifier(key,slot))
            return self.limit if row is None else max(0,self.limit-row.hits)

    def allow(self,key):
        now=int(time.time()); slot=now//self.seconds
        identifier=self._identifier(key,slot)
        def increment(s):
            return s.execute(update(RateWindow).where(RateWindow.key==identifier,RateWindow.hits<self.limit).values(hits=RateWindow.hits+1)).rowcount==1
        try:
            with self.db.transaction() as s:
                if increment(s): return True
                if s.get(RateWindow,identifier): return False
                s.add(RateWindow(key=identifier,hits=1,expires=(slot+1)*self.seconds));s.flush()
                return True
        except IntegrityError:
            with self.db.transaction() as s: return increment(s)
    def prune(self):
        with self.db.transaction() as s: return s.execute(delete(RateWindow).where(RateWindow.expires<=int(time.time()))).rowcount
