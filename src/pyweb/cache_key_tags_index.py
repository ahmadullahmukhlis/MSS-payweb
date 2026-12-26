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

    def snapshot(self):
        with self._lock: return {k:tuple(sorted(v)) for k,v in self._keys.items()}

    def assign_many(self,entries):
        if not isinstance(entries,dict) or len(entries)>1000: raise ValueError('Invalid entries')
        prepared=TagIndex()
        for k,v in entries.items(): prepared.assign(k,v)
        rows=prepared.snapshot()
        with self._lock:
            for key in entries: self.assign(key,rows.get(key,()))
        return len(entries)

    def restore(self,document):
        if not isinstance(document,dict) or len(document)>10000: raise ValueError('Invalid checkpoint')
        prepared=TagIndex()
        for k,v in document.items(): prepared.assign(k,v)
        with self._lock: self._keys=prepared._keys;self._tags=prepared._tags
        return self

    def tag_report(self):
        with self._lock: return {'keys':len(self._keys),'tags':len(self._tags),'memberships':sum(map(len,self._keys.values()))}

    def key_membership_report(self,keys):
        from itertools import islice
        if isinstance(keys,(str,bytes)): raise ValueError('Invalid keys')
        rows=tuple(islice(keys,1001))
        if len(rows)>1000 or any(not isinstance(k,str) or not k for k in rows): raise ValueError('Invalid keys')
        with self._lock: return {k:tuple(sorted(self._keys.get(k,()))) for k in rows}

    def remove_many(self,keys):
        rows=self.key_membership_report(keys)
        with self._lock:
            count=sum(k in self._keys for k in rows)
            for k in rows: self.remove(k)
            return count

    def compare_and_assign(self,key,expected,tags):
        prepared=TagIndex();prepared.assign(key,expected);wanted=prepared.tags(key);prepared.assign(key,tags);new=prepared.tags(key)
        with self._lock:
            if self.tags(key)!=wanted: return False
            self.assign(key,new);return True

    def require_consistent(self):
        with self._lock:
            expected={}
            for key,tags in self._keys.items():
                for tag in tags: expected.setdefault(tag,set()).add(key)
            if expected!=self._tags or any(not v for v in self._keys.values()): raise RuntimeError('Tag index inconsistent')
            return self

    def invalidate_budgeted(self,tags,*,maximum):
        if type(maximum) is not int or maximum<0: raise ValueError('Invalid invalidation budget')
        with self._lock:
            keys=self.keys_any(tags)
            if len(keys)>maximum: raise ValueError('Invalidation budget exceeded')
            for key in keys: self.remove(key)
            return keys

    def clone(self):
        return TagIndex().restore(self.snapshot())


    def compare_and_assign_many(self,expected,updates):
        """Validate the complete batch before comparing or changing memberships."""
        if not isinstance(expected,dict) or not isinstance(updates,dict) or not 1<=len(expected)<=1000 or expected.keys()!=updates.keys():
            raise ValueError("Invalid comparison batch")
        old=TagIndex()
        new=TagIndex()
        for key in expected:
            old.assign(key,expected[key])
            new.assign(key,updates[key])
        with self._lock:
            if any(self.tags(key)!=old.tags(key) for key in expected):
                return False
            for key in expected:self.assign(key,new.tags(key))
            return True
