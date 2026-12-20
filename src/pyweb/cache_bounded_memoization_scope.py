class MemoScope:
    def __init__(self,*,limit=128):
        if type(limit) is not int or not 1<=limit<=4096:raise ValueError("Invalid limit")
        self.limit=limit
        self.values={}
        self._loading=set()
    def remember(self,key,load):
        if key in self.values:return self.values[key]
        if not callable(load):raise TypeError("Expected loader")
        if key in self._loading:raise RuntimeError("Recursive memoization")
        if len(self.values)+len(self._loading)>=self.limit:raise RuntimeError("Memoization capacity exceeded")
        self._loading.add(key)
        try:
            value=load()
            self.values[key]=value
            return value
        finally:self._loading.remove(key)
    def forget(self,key):self.values.pop(key,None)
    def clear(self):self.values.clear()
    def remember_many(self,keys,load):
        from itertools import islice
        if not callable(load) or isinstance(keys,(str,bytes)):raise ValueError("Invalid bulk loader")
        raw=tuple(islice(keys,self.limit+1))
        if len(raw)>self.limit:raise ValueError("Bulk inventory exceeds limit")
        unique=tuple(dict.fromkeys(raw))
        if any(k in self._loading for k in unique):raise RuntimeError("Recursive memoization")
        if len(self.values)+len(self._loading)+sum(k not in self.values for k in unique)>self.limit:raise RuntimeError("Memoization capacity exceeded")
        return {k:self.remember(k,lambda k=k:load(k)) for k in unique}

    def contains(self,key):
        return key in self.values

    def get(self,key,default=None):
        return self.values.get(key,default)

    def remaining(self):
        return self.limit-len(self.values)-len(self._loading)

    def keys(self):
        return tuple(self.values)

    def remember_loaders(self,loaders):
        if not isinstance(loaders,dict) or len(loaders)>self.limit or any(not callable(v) for v in loaders.values()):raise ValueError("Invalid loaders")
        if set(loaders)&self._loading:raise RuntimeError("Recursive memoization")
        missing=[k for k in loaders if k not in self.values]
        if len(missing)>self.remaining():raise RuntimeError("Memoization capacity exceeded")
        self._loading.update(missing)
        try:
            staged={k:loaders[k]() for k in missing}
            if len(set(staged)-self.values.keys())+len(self.values)>self.limit:raise RuntimeError("Memoization capacity exceeded")
            self.values.update(staged)
            return {k:self.values[k] for k in loaders}
        finally:self._loading.difference_update(missing)

    def forget_many(self,keys):
        from itertools import islice
        if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
        keys=tuple(islice(keys,self.limit+1))
        if len(keys)>self.limit:raise ValueError("Key budget exceeded")
        removed=0
        for key in keys:
            if key in self.values:self.forget(key);removed+=1
        return removed

    def replace(self,key,value):
        if key not in self.values:raise KeyError(key)
        self.values[key]=value
        return value

    def pop(self,key,default=None):
        return self.values.pop(key,default)

    def snapshot(self):
        return dict(self.values)

    def fork(self):
        result=MemoScope(limit=self.limit)
        result.values=dict(self.values)
        return result
