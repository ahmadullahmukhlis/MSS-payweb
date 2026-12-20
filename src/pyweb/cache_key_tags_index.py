from threading import RLock

class TagIndex:
    def __init__(self):
        self._tags={}
        self._keys={}
        self._lock=RLock()
    def assign(self,key,tags):
        if not isinstance(key,str) or not key or isinstance(tags,str): raise ValueError("Invalid key or tags")
        tags=set(tags)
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
