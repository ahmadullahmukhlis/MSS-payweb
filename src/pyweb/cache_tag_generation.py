import hashlib,json,secrets
from itertools import islice
from collections.abc import Mapping

def _name(value):
    if not isinstance(value,str) or not 1<=len(value)<=1024 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid cache name")
    return value

class TaggedCache:
    def __init__(self,cache,*,namespace="tags",generation_ttl=86400,atomic_init=False):
        if type(generation_ttl) is not int or not 60<=generation_ttl<=2592000:raise ValueError("Invalid generation lifetime")
        if type(atomic_init) is not bool or atomic_init and not callable(getattr(cache,'add',None)):
            raise ValueError('Atomic generation initialization requires cache.add')
        if any(not callable(getattr(cache,name,None)) for name in ("get","put")):raise TypeError("Expected cache backend")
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
        if isinstance(tags,(str,bytes,Mapping)):raise ValueError("Invalid tags")
        try:raw=tuple(islice(iter(tags),33))
        except TypeError:raise ValueError("Invalid tags") from None
        if not 1<=len(raw)<=32:raise ValueError("Invalid tags")
        return sorted(set(_name(t) for t in raw))
    def generation_snapshot(self,tags):
        return tuple((t,self._generation(t)) for t in self._tags(tags))

    def _entry_snapshot(self,snapshot,key):
        return self._key(["entry",_name(key),list(snapshot)])

    def _entry(self,tags,key):
        key=_name(key)
        return self._entry_snapshot(self.generation_snapshot(tags),key)

    def get_many(self,tags,keys):
        keys=_entry_keys(keys);tags=self._tags(tags)
        if not keys:return {}
        snapshot=self.generation_snapshot(tags);missing=object()
        result={}
        for key in keys:
            value=self.cache.get(self._entry_snapshot(snapshot,key),missing)
            if value is not missing:result[key]=value
        return result if self.generation_snapshot(tags)==snapshot else {}

    def remember(self,tags,key,loader,*,ttl=60):
        """Never publish a loaded value under a newer invalidation generation."""
        from .orm_tools import sync_call
        key=_name(key);tags=self._tags(tags)
        validate_entry_ttl(self,ttl)
        if not callable(loader):raise TypeError("Expected loader")
        snapshot=self.generation_snapshot(tags);entry=self._entry_snapshot(snapshot,key)
        missing=object();value=self.cache.get(entry,missing)
        if value is not missing and self.generation_snapshot(tags)==snapshot:return value
        value=sync_call(loader)
        if self.generation_snapshot(tags)!=snapshot:raise RuntimeError("Tag generation changed")
        self.cache.put(entry,value,ttl)
        return value

    def put_many(self,tags,entries,*,ttl=60):
        tags=self._tags(tags);validate_entry_ttl(self,ttl)
        if not isinstance(entries,Mapping) or len(entries)>100:raise ValueError("Invalid entries")
        keys=_entry_keys(tuple(entries.keys()));rows={k:entries[k] for k in keys}
        if not rows:return 0
        snapshot=self.generation_snapshot(tags)
        for key,value in rows.items():self.cache.put(self._entry_snapshot(snapshot,key),value,ttl)
        return len(rows)
    def put(self,tags,key,value,ttl=60):
        if type(ttl) is not int or not 1<=ttl<self.ttl:raise ValueError("Invalid entry TTL")
        self.cache.put(self._entry(tags,key),value,ttl)
    def get(self,tags,key,default=None):return self.cache.get(self._entry(tags,key),default)
    def invalidate(self,tag):self.cache.put(self._key(["tag",_name(tag)]),secrets.token_hex(16),self.ttl)
    def invalidate_many(self,tags):
        names=self._tags(tags)
        for tag in names:self.invalidate(tag)
        return len(names)

def _entry_keys(keys):
    if not isinstance(keys,(tuple,list)) or len(keys)>100:raise ValueError("Invalid keys")
    return tuple(dict.fromkeys(_name(k) for k in keys))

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
    keys=tuple(dict.fromkeys(validate_tag(k) for k in keys))
    return tagged.get_many(tags,keys)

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
