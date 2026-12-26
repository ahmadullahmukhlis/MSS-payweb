import hashlib,json,secrets
from itertools import islice

def _name(value):
    if not isinstance(value,str) or not 1<=len(value)<=1024 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid cache name")
    return value

class TaggedCache:
    def __init__(self,cache,*,namespace="tags",generation_ttl=86400,atomic_init=False):
        if type(generation_ttl) is not int or not 60<=generation_ttl<=2592000:raise ValueError("Invalid generation lifetime")
        if type(atomic_init) is not bool or atomic_init and not callable(getattr(cache,'add',None)):
            raise ValueError('Atomic generation initialization requires cache.add')
        self.cache,self.namespace,self.ttl=cache,_name(namespace),generation_ttl
        self.atomic_init=atomic_init
    def _key(self,parts):
        return self.namespace+":"+hashlib.sha256(json.dumps(parts,separators=(",",":")).encode()).hexdigest()
    def _generation(self,tag):
        key=self._key(["tag",tag])
        value=self.cache.get(key)
        if self.atomic_init:
            # Never overwrite a generation created by a concurrent invalidation.
            # The backend must implement atomic add-if-absent.
            for _ in range(8):
                if value is not None:
                    if not isinstance(value,str) or len(value)!=32 or any(c not in "0123456789abcdef" for c in value):
                        raise ValueError("Invalid cache generation")
                    return value
                candidate=secrets.token_hex(16)
                if self.cache.add(key,candidate,self.ttl) is True:return candidate
                value=self.cache.get(key)
            raise RuntimeError("Cache generation unavailable")
        if value is None:
            value=secrets.token_hex(16)
            self.cache.put(key,value,self.ttl)
        elif not isinstance(value,str) or len(value)!=32 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("Invalid cache generation")
        return value
    def _tags(self,tags):
        if isinstance(tags,(str,bytes)):raise ValueError("Invalid tags")
        raw=tuple(islice(tags,33))
        if not 1<=len(raw)<=32:raise ValueError("Invalid tags")
        return sorted(set(_name(t) for t in raw))
    def _entry(self,tags,key):
        key=_name(key)
        tags=self._tags(tags)
        return self._key(["entry",key,[(t,self._generation(t)) for t in tags]])
    def put(self,tags,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<self.ttl:raise ValueError("Invalid entry TTL")
        self.cache.put(self._entry(tags,key),value,ttl)
    def get(self,tags,key,default=None):return self.cache.get(self._entry(tags,key),default)
    def invalidate(self,tag):self.cache.put(self._key(["tag",_name(tag)]),secrets.token_hex(16),self.ttl)
    def invalidate_many(self,tags):
        names=self._tags(tags)
        for tag in names:self.invalidate(tag)
        return len(names)

def validate_tag(tag):
    if not isinstance(tag,str) or not 1<=len(tag)<=128 or any(ord(c)<32 or ord(c)==127 for c in tag):raise ValueError("Invalid tag")
    return tag

def normalize_tags(tags):
    if not isinstance(tags,(list,tuple)) or not 1<=len(tags)<=32:raise ValueError("Invalid tags")
    return tuple(sorted(set(validate_tag(t) for t in tags)))

def validate_entry_ttl(tagged,ttl):
    if type(ttl) is not int or not 1<=ttl<tagged.ttl:raise ValueError("Invalid entry TTL")
    return ttl

def put_checked(tagged,tags,key,value,*,ttl=60):
    tagged.put(normalize_tags(tags),validate_tag(key),value,validate_entry_ttl(tagged,ttl))
    return value

def get_checked(tagged,tags,key,default=None):
    return tagged.get(normalize_tags(tags),validate_tag(key),default)

def lookup_many(tagged,tags,keys):
    tags=normalize_tags(tags)
    if not isinstance(keys,(tuple,list)) or len(keys)>100:raise ValueError("Invalid keys")
    keys=tuple(dict.fromkeys(validate_tag(k) for k in keys));missing=object();result={}
    for k in keys:
        value=get_checked(tagged,tags,k,missing)
        if value is not missing:result[k]=value
    return result

def invalidate_many(tagged,tags):
    tags=normalize_tags(tags)
    for tag in tags:tagged.invalidate(tag)
    return tags

def invalidate_authorized(tagged,tags,*,actor,authorize):
    from .orm_tools import sync_call
    tags=normalize_tags(tags)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,t) is not True for t in tags):raise PermissionError("Invalidation denied")
    return invalidate_many(tagged,tags)

def tagged_scope(tagged,namespace,*,generation_ttl=None):
    ttl=tagged.ttl if generation_ttl is None else generation_ttl
    return TaggedCache(tagged.cache,namespace=validate_tag(namespace),generation_ttl=ttl,atomic_init=tagged.atomic_init)

def tag_report(tagged,tags,keys):
    rows=lookup_many(tagged,tags,keys)
    return {"tags":normalize_tags(tags),"hits":len(rows),"misses":len(set(keys))-len(rows)}
