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
