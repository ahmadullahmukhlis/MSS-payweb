from threading import RLock

class TagIndex:
    def __init__(self):
        self._tags={}
        self._keys={}
        self._lock=RLock()
    def assign(self,key,tags):
        if not isinstance(key,str) or not key or isinstance(tags,str): raise ValueError("Invalid key or tags")
        from itertools import islice
        rows=tuple(islice(tags,101))
        if len(rows)>100:raise ValueError('Too many tags')
        tags=set(rows)
        if any(not isinstance(t,str) or not t for t in tags): raise ValueError("Invalid tag")
        with self._lock:
            self.remove(key)
            if tags: self._keys[key]=tags
            for tag in tags: self._tags.setdefault(tag,set()).add(key)
    def remove(self,key):
        with self._lock:
            for tag in self._keys.pop(key,()):
                self._tags[tag].discard(key)
                if not self._tags[tag]: del self._tags[tag]
    def keys(self,tag):
        with self._lock: return tuple(sorted(self._tags.get(tag,())))
    def invalidate(self,tag):
        with self._lock:
            keys=self.keys(tag)
            for key in keys: self.remove(key)
            return keys

    def invalidate_many(self,tags):
        from itertools import islice
        if isinstance(tags,(str,bytes)):raise ValueError("Expected tag inventory")
        rows=tuple(islice(tags,101))
        if len(rows)>100 or any(not isinstance(tag,str) or not tag for tag in rows):raise ValueError("Invalid tags")
        with self._lock:
            keys=tuple(sorted({key for tag in rows for key in self._tags.get(tag,())}))
            for key in keys:self.remove(key)
            return keys

    def tags(self,key):
        with self._lock: return tuple(sorted(self._keys.get(key,())))

    def all_tags(self):
        with self._lock: return tuple(sorted(self._tags))

    def has_tag(self,tag):
        with self._lock: return tag in self._tags

    def key_count(self,tag):
        with self._lock: return len(self._tags.get(tag,()))

    def add_tags(self,key,tags):
        from itertools import islice
        if isinstance(tags,(str,bytes)): raise ValueError('Expected tags')
        rows=tuple(islice(tags,101))
        if len(rows)>100: raise ValueError('Too many tags')
        with self._lock: self.assign(key,(*self.tags(key),*rows))

    def remove_tag(self,key,tag):
        with self._lock:
            tags=self.tags(key)
            if tag not in tags: return False
            self.assign(key,[v for v in tags if v!=tag]);return True

    def keys_all(self,tags):
        if not isinstance(tags,(tuple,list)) or not 1<=len(tags)<=100 or any(not isinstance(v,str) or not v for v in tags): raise ValueError('Invalid tags')
        with self._lock: return tuple(sorted(set.intersection(*(set(self._tags.get(tag,())) for tag in tags))))

    def keys_any(self,tags):
        if not isinstance(tags,(tuple,list)) or len(tags)>100 or any(not isinstance(v,str) or not v for v in tags): raise ValueError('Invalid tags')
        with self._lock: return tuple(sorted(set().union(*(self._tags.get(tag,()) for tag in tags))))

    def invalidate_all(self,tags):
        with self._lock:
            keys=self.keys_all(tags)
            for key in keys: self.remove(key)
            return keys

    def clear(self):
        with self._lock:
            count=len(self._keys);self._keys.clear();self._tags.clear();return count
