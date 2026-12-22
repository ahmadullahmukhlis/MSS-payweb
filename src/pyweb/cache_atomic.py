"""Atomic Redis cache tags and owner-checked expiring locks."""
from .watcher_hooks import observed, run_scheduled
import hashlib
import json
import secrets
from contextlib import contextmanager


def _name(value):
    if not isinstance(value,str) or not 1<=len(value)<=250 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError('Invalid cache name')
    return value


def _hash(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _ttl(value):
    if type(value) is not int or not 1<=value<=2592000:
        raise ValueError('TTL must be between 1 and 2592000 seconds')
    return value


PUT = """
for i=2,#KEYS do
  local version=redis.call('GET',KEYS[i])
  if not version then
    version=ARGV[3]
    redis.call('SET',KEYS[i],version)
  end
  redis.call('HSET',KEYS[1],'v'..i,version)
end
redis.call('HSET',KEYS[1],'data',ARGV[1])
redis.call('EXPIRE',KEYS[1],ARGV[2])
return 1
"""
GET = """
for i=2,#KEYS do
  local version=redis.call('GET',KEYS[i])
  if not version or version~=redis.call('HGET',KEYS[1],'v'..i) then
    return false
  end
end
return redis.call('HGET',KEYS[1],'data')
"""
RELEASE = """
if redis.call('GET',KEYS[1])==ARGV[1] then
  return redis.call('DEL',KEYS[1])
end
return 0
"""
RENEW = """
if redis.call('GET',KEYS[1])==ARGV[1] then
  return redis.call('EXPIRE',KEYS[1],ARGV[2])
end
return 0
"""
FLUSH = """
for i=1,#KEYS do redis.call('SET',KEYS[i],ARGV[1]) end
return #KEYS
"""


class LockUnavailable(RuntimeError):
    pass


class CacheLock:
    def __init__(self,client,key,owner):
        self._client=client
        self._key=key
        self._owner=owner

    @observed('redis','release')
    def release(self):
        return bool(self._client.eval(RELEASE,1,self._key,self._owner))

    @observed('redis','renew')
    def renew(self,ttl):
        return bool(self._client.eval(RENEW,1,self._key,self._owner,_ttl(ttl)))


class AtomicCache:
    """All keys in one namespace share a Redis Cluster hash slot."""
    def __init__(self,client,*,namespace='default'):
        self.client=client
        self.prefix='pyweb:atomic:{'+_hash(_name(namespace))+'}:'

    @observed('redis','lock')
    def lock(self,name,ttl=30):
        key=self.prefix+'lock:'+_hash(_name(name))
        owner=secrets.token_hex(32)
        if not self.client.set(key,owner,nx=True,ex=_ttl(ttl)):
            return None
        return CacheLock(self.client,key,owner)

    @contextmanager
    def hold(self,name,ttl=30):
        lock=self.lock(name,ttl)
        if lock is None:
            raise LockUnavailable('Cache lock unavailable')
        try:yield lock
        finally:lock.release()

    def tags(self,*names):
        if not 1<=len(names)<=16:
            raise ValueError('Specify 1 to 16 cache tags')
        values=tuple(sorted(set(_name(name) for name in names)))
        return TaggedCache(self,values)


class TaggedCache:
    def __init__(self,cache,tags):
        self.cache=cache
        self._tags=tuple(cache.prefix+'tag:'+_hash(tag) for tag in tags)
        self._prefix=cache.prefix+'data:'+_hash(json.dumps(tags))+':'

    def forget_many(self,keys):
        from itertools import islice
        if isinstance(keys,(str,bytes)):
            raise ValueError("Expected key collection")
        raw=tuple(islice(keys,501))
        if len(raw)>500:
            raise ValueError("Too many cache keys")
        names=tuple(dict.fromkeys(self._key(key) for key in raw))
        return self.cache.client.delete(*names) if names else 0

    def _key(self,key):
        return self._prefix+_hash(_name(key))

    @observed('cache','put',also_redis=True)
    def put(self,key,value,ttl=60):
        raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        if len(raw.encode('utf-8'))>1048576:
            raise ValueError('Cache value too large')
        keys=(self._key(key),*self._tags)
        self.cache.client.eval(PUT,len(keys),*keys,raw,_ttl(ttl),secrets.token_hex(32))

    @observed('cache','get',also_redis=True)
    def get(self,key,default=None):
        keys=(self._key(key),*self._tags)
        raw=self.cache.client.eval(GET,len(keys),*keys)
        if raw is None:
            return default
        if not isinstance(raw,(str,bytes)) or len(raw if isinstance(raw,bytes) else raw.encode("utf-8"))>1048576:
            raise ValueError("Invalid cache value")
        def invalid(value):
            raise ValueError("Non-finite cache value")
        return json.loads(raw,parse_constant=invalid)

    @observed('cache','forget',also_redis=True)
    def forget(self,key):
        return bool(self.cache.client.delete(self._key(key)))

    @observed('cache','flush',also_redis=True)
    def flush(self):
        """Invalidate every entry sharing ANY selected tag, without scanning Redis."""
        return self.cache.client.eval(FLUSH,len(self._tags),*self._tags,secrets.token_hex(32))

def validate_names(names,*,limit=100):
    from itertools import islice
    if isinstance(names,str) or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid name selection")
    rows=tuple(islice(names,limit+1))
    if not rows or len(rows)>limit:raise ValueError("Invalid name selection")
    return tuple(dict.fromkeys(_name(n) for n in rows))

def lease_key(cache,name):
    return cache.prefix+"lock:"+_hash(_name(name))

def require_lock(cache,name,*,ttl=30):
    lock=cache.lock(_name(name),_ttl(ttl))
    if lock is None:raise LockUnavailable("Cache lock unavailable")
    return lock

@contextmanager
def hold_many(cache,names,*,ttl=30):
    names=sorted(validate_names(names,limit=16));_ttl(ttl)
    with __import__("contextlib").ExitStack() as stack:
        locks={n:stack.enter_context(cache.hold(n,ttl)) for n in names}
        yield locks

def require_renewal(lock,ttl):
    if not lock.renew(_ttl(ttl)):raise LockUnavailable("Lease ownership lost")
    return lock

def tag_selection(cache,names):
    return cache.tags(*validate_names(names,limit=16))

def tagged_lookup(tagged,keys):
    missing=object();rows={}
    for key in validate_names(keys):
        value=tagged.get(key,missing)
        if value is not missing:rows[key]=value
    return rows

def tagged_put_many(tagged,values,*,ttl=60):
    if not isinstance(values,dict):raise ValueError("Expected mapping")
    keys=validate_names(values);_ttl(ttl)
    for key in keys:
        if len(json.dumps(values[key],allow_nan=False,ensure_ascii=False,separators=(",",":")).encode())>1048576:raise ValueError("Cache value too large")
    for key in keys:tagged.put(key,values[key],ttl)
    return len(keys)

def tagged_forget_many(tagged,keys):
    return tuple(k for k in validate_names(keys) if tagged.forget(k))

def run_locked(cache,name,callback,*,ttl=30):
    if not callable(callback):raise TypeError("Callback required")
    from .orm_tools import sync_call
    with cache.hold(_name(name),_ttl(ttl)) as lock:
        return sync_call(callback,lock)

TAG_SNAPSHOT = """
local result={}
for i=1,#KEYS do
  local v=redis.call('GET',KEYS[i])
  if not v then
    v=ARGV[1]
    redis.call('SET',KEYS[i],v)
  end
  result[i]=v
end
return result
"""
TAG_PUT_IF_CURRENT = """
for i=2,#KEYS do
  local v=redis.call('GET',KEYS[i])
  if not v or v~=ARGV[i+1] then return 0 end
end
for i=2,#KEYS do redis.call('HSET',KEYS[1],'v'..i,ARGV[i+1]) end
redis.call('HSET',KEYS[1],'data',ARGV[1])
redis.call('EXPIRE',KEYS[1],ARGV[2])
return 1
"""

def tag_snapshot(tagged):
    values=tagged.cache.client.eval(TAG_SNAPSHOT,len(tagged._tags),*tagged._tags,secrets.token_hex(32))
    if len(values)!=len(tagged._tags):raise RuntimeError("Tag inventory mismatch")
    return tuple(v.decode("ascii") if isinstance(v,bytes) else v for v in values)

def tag_snapshot_validate(tagged,versions):
    import re
    if not isinstance(versions,(list,tuple)) or len(versions)!=len(tagged._tags) or any(not isinstance(v,str) or not re.fullmatch(r"[0-9a-f]{64}",v) for v in versions):raise ValueError("Invalid snapshot")
    return tuple(versions)

def tag_snapshot_current(tagged,versions):
    return tag_snapshot(tagged)==tag_snapshot_validate(tagged,versions)

def tag_value_encode(value):
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    if len(raw.encode())>1048576:raise ValueError("Cache value too large")
    return raw

def tag_put_if_current(tagged,key,value,versions,*,ttl=60):
    versions=tag_snapshot_validate(tagged,versions);raw=tag_value_encode(value)
    keys=(tagged._key(key),*tagged._tags)
    return bool(tagged.cache.client.eval(TAG_PUT_IF_CURRENT,len(keys),*keys,raw,_ttl(ttl),*versions))

def tag_load_if_current(tagged,key,loader,*,ttl=60):
    from .orm_tools import sync_call
    absent=object();value=tagged.get(key,absent)
    if value is not absent:return {"value":value,"hit":True,"stored":False}
    versions=tag_snapshot(tagged);value=sync_call(loader)
    return {"value":value,"hit":False,"stored":tag_put_if_current(tagged,key,value,versions,ttl=ttl)}

def tag_snapshot_digest(tagged,versions):
    versions=tag_snapshot_validate(tagged,versions)
    return _hash(json.dumps([tagged._tags,versions],separators=(",",":")))

def tag_snapshot_report(tagged,versions):
    return {"tags":len(tagged._tags),"digest":tag_snapshot_digest(tagged,versions),"current":tag_snapshot_current(tagged,versions)}

def tag_require_snapshot(tagged,versions):
    if not tag_snapshot_current(tagged,versions):raise RuntimeError("Tags invalidated")
    return tuple(versions)

def tag_load_locked(tagged,key,loader,*,ttl=60,lock_ttl=30):
    with tagged.cache.hold("tagload:"+_hash(tagged._key(key)),lock_ttl):
        return tag_load_if_current(tagged,key,loader,ttl=ttl)
