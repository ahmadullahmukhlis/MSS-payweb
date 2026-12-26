import hashlib
import json
from itertools import islice

def _part(value):
    if not isinstance(value,str) or not 1<=len(value)<=1024 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid cache key component")
    return value

class VersionedCache:
    def __init__(self,cache,namespace,version):
        self.cache,self.namespace,self.version=cache,_part(namespace),_part(version)
    def key(self,key):
        return "versioned:"+hashlib.sha256(json.dumps([self.namespace,self.version,_part(key)],separators=(",",":")).encode()).hexdigest()
    def get(self,key,default=None):return self.cache.get(self.key(key),default)
    def put(self,key,value,ttl=60):return self.cache.put(self.key(key),value,ttl)
    def forget(self,key):return self.cache.forget(self.key(key))
    def with_version(self,version):return VersionedCache(self.cache,self.namespace,version)
    def forget_many(self,keys):
        if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
        raw=tuple(islice(keys,501))
        if len(raw)>500:raise ValueError("Too many keys")
        prepared=[self.key(k) for k in raw]
        for key in dict.fromkeys(prepared):self.cache.forget(key)
        return len(set(prepared))


    def with_namespace(self,namespace):
        return VersionedCache(self.cache,namespace,self.version)

    def keys(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>1000 or any(not isinstance(k,str) or not k for k in keys) or len(set(keys))!=len(keys):raise ValueError("Invalid keys")
        return {key:self.key(key) for key in keys}

    def get_many(self,keys,default=None):
        """Read distinct logical keys using this version namespace."""
        if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
        raw=tuple(islice(keys,501))
        if len(raw)>500:raise ValueError("Too many keys")
        prepared={key:self.key(key) for key in raw}
        return {key:self.cache.get(physical,default) for key,physical in prepared.items()}

    def put_many(self,values,ttl=60):
        if not isinstance(values,dict) or type(ttl) is not int or not 1<=ttl<=2**31-1:raise ValueError("Invalid batch")
        keys=self.keys(list(values))
        return {name:self.cache.put(key,values[name],ttl) for name,key in keys.items()}


    def contains(self,key):
        marker=object()
        return self.get(key,marker) is not marker

    def missing(self,keys):
        marker=object()
        return tuple(name for name,value in self.get_many(keys,marker).items() if value is marker)

    def get_previous(self,key,previous,default=None):
        marker=object()
        value=self.get(key,marker)
        return self.with_version(previous).get(key,default) if value is marker else value

    def promote_previous(self,key,previous,*,ttl=60):
        marker=object()
        value=self.get(key,marker)
        if value is not marker:return False
        value=self.with_version(previous).get(key,marker)
        if value is marker:return False
        self.put(key,value,ttl)
        return True


def version_chain(cache,versions):
    if isinstance(versions,(str,bytes)): raise ValueError('Expected versions')
    rows=tuple(islice(versions,33))
    if not rows or len(rows)>32 or len(set(rows))!=len(rows): raise ValueError('Invalid version chain')
    return tuple(cache.with_version(v) for v in rows)


def version_lookup(cache,key,versions,default=None):
    marker=object()
    for view in version_chain(cache,versions):
        value=view.get(key,marker)
        if value is not marker: return {'found':True,'version':view.version,'value':value}
    return {'found':False,'version':None,'value':default}


def version_promote(cache,key,versions,*,ttl=60):
    if type(ttl) is not int or not 1<=ttl<=2592000: raise ValueError('Invalid TTL')
    marker=object();existing=cache.get(key,marker)
    if existing is not marker: return False
    row=version_lookup(cache,key,versions)
    if not row['found']: return False
    cache.put(key,row['value'],ttl);return True


def version_inventory(cache,keys,versions):
    if not isinstance(keys,(list,tuple)) or len(keys)>500 or len(set(keys))!=len(keys): raise ValueError('Invalid keys')
    views=version_chain(cache,versions);marker=object()
    return {k:tuple(v.version for v in views if v.get(k,marker) is not marker) for k in keys}


def version_missing(cache,keys,versions):
    return tuple(k for k,v in version_inventory(cache,keys,versions).items() if not v)


def version_compare(cache,keys,left,right):
    rows=version_inventory(cache,keys,[left,right])
    return {'left_only':tuple(k for k,v in rows.items() if v==(left,)),'right_only':tuple(k for k,v in rows.items() if v==(right,)),'both':tuple(k for k,v in rows.items() if len(v)==2),'missing':tuple(k for k,v in rows.items() if not v)}


def version_promotion_plan(cache,keys,previous):
    return version_compare(cache,keys,previous,cache.version)['left_only']


def version_promote_many(cache,keys,previous,*,ttl=60):
    rows=version_promotion_plan(cache,keys,previous)
    return tuple(k for k in rows if version_promote(cache,k,[previous],ttl=ttl))


def version_invalidate_many(cache,keys,versions,*,confirmed=False):
    if confirmed is not True: raise PermissionError('Confirmation required')
    if not isinstance(keys,(list,tuple)) or len(keys)>500: raise ValueError('Invalid keys')
    views=version_chain(cache,versions)
    for k in keys: _part(k)
    return {v.version:v.forget_many(keys) for v in views}


def version_rollout_report(cache,keys,previous):
    report=version_compare(cache,keys,previous,cache.version)
    return {**report,'promotion_count':len(report['left_only']),'current_count':len(report['both'])+len(report['right_only'])}


def version_transform_promote(cache,key,previous,transform,*,validate,ttl=60):
    """Migrate a previous version only when the current version is absent.

    This helper is not atomic across workers; use backend-level synchronization
    when concurrent writers must not overwrite one another.
    """
    from .orm_tools import sync_call
    from copy import deepcopy
    if not callable(transform) or not callable(validate) or type(ttl) is not int or not 1<=ttl<=2**31-1:
        raise ValueError("Invalid promotion policy")
    cache.key(key)
    version_chain(cache,[previous])
    if previous==cache.version:raise ValueError("Expected previous version")
    marker=object()
    if cache.get(key,marker) is not marker:return False
    value=cache.with_version(previous).get(key,marker)
    if value is marker:return False
    result=sync_call(transform,deepcopy(value))
    if sync_call(validate,deepcopy(result)) is not True:raise ValueError("Invalid migrated payload")
    if cache.get(key,marker) is not marker:return False
    cache.put(key,result,ttl)
    return True
