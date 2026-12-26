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
            from .orm_tools import sync_call
            value=sync_call(load)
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

    def set(self,key,value):
        if key in self._loading: raise RuntimeError('Recursive memoization')
        if key not in self.values and self.remaining()<1: raise RuntimeError('Memoization capacity exceeded')
        self.values[key]=value
        return value

    def set_many(self,values):
        if not isinstance(values,dict) or len(values)>self.limit: raise ValueError('Invalid values')
        if values.keys()&self._loading: raise RuntimeError('Recursive memoization')
        if len(values.keys()-self.values.keys())>self.remaining(): raise RuntimeError('Memoization capacity exceeded')
        self.values.update(values);return len(values)

    def add(self,key,value):
        if key in self.values: return False
        self.set(key,value);return True

    def require(self,key):
        return self.values[key]

    def get_many(self,keys,default=None):
        if not isinstance(keys,(tuple,list)) or len(keys)>self.limit: raise ValueError('Invalid key selection')
        return {key:self.get(key,default) for key in keys}

    def missing(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>self.limit: raise ValueError('Invalid key selection')
        return tuple(k for k in dict.fromkeys(keys) if k not in self.values)

    def compare_and_swap(self,key,expected,value):
        if key in self._loading: raise RuntimeError('Recursive memoization')
        if key not in self.values or type(self.values[key]) is not type(expected) or self.values[key]!=expected: return False
        self.values[key]=value;return True

    def update(self,key,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        if key in self._loading: raise RuntimeError('Recursive memoization')
        return self.set(key,sync_call(callback,self.require(key)))

    def count(self):
        return len(self.values)

    def is_full(self):
        return self.remaining()==0

    def checkpoint(self):
        if self._loading: raise RuntimeError("Active memoization")
        return {"limit":self.limit,"values":self.snapshot()}

    def restore(self,checkpoint):
        if self._loading: raise RuntimeError("Active memoization")
        if not isinstance(checkpoint,dict) or set(checkpoint)!={"limit","values"} or type(checkpoint["limit"]) is not int or checkpoint["limit"]!=self.limit or not isinstance(checkpoint["values"],dict) or len(checkpoint["values"])>self.limit: raise ValueError("Invalid checkpoint")
        self.values=dict(checkpoint["values"])
        return self

    def require_many(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>self.limit: raise ValueError("Invalid keys")
        return {k:self.require(k) for k in keys}

    def merge_disjoint(self,other):
        if not isinstance(other,MemoScope) or other._loading or self._loading: raise ValueError("Invalid scope")
        if self.values.keys()&other.values.keys(): raise ValueError("Overlapping keys")
        return self.set_many(other.snapshot())

    def report(self):
        return {"limit":self.limit,"stored":len(self.values),"loading":len(self._loading),"remaining":self.remaining()}

    def remember_checked(self,key,load,validate):
        from .orm_tools import sync_call
        if not callable(load) or not callable(validate): raise TypeError("Expected callbacks")
        def checked():
            value=sync_call(load)
            if sync_call(validate,value) is not True: raise ValueError("Invalid loaded value")
            return value
        if key in self.values:
            if sync_call(validate,self.values[key]) is not True: raise ValueError("Invalid cached value")
            return self.values[key]
        return self.remember(key,checked)

    def remember_checked_many(self,loaders,validate):
        from .orm_tools import sync_call
        if not isinstance(loaders,dict) or not callable(validate) or any(not callable(v) for v in loaders.values()): raise ValueError("Invalid callbacks")
        def checked(k,loader):
            v=sync_call(loader)
            if sync_call(validate,k,v) is not True: raise ValueError("Invalid loaded value")
            return v
        for k in loaders.keys()&self.values.keys():
            if sync_call(validate,k,self.values[k]) is not True: raise ValueError("Invalid cached value")
        return self.remember_loaders({k:lambda k=k,fn=fn:checked(k,fn) for k,fn in loaders.items()})

    def retain(self,keys):
        if self._loading: raise RuntimeError("Active memoization")
        if not isinstance(keys,(tuple,list,set,frozenset)) or len(keys)>self.limit: raise ValueError("Invalid keys")
        keep=set(keys)
        return self.forget_many([k for k in self.values if k not in keep])

    def changed_keys(self,checkpoint):
        if not isinstance(checkpoint,dict) or len(checkpoint)>self.limit: raise ValueError("Invalid snapshot")
        return tuple(k for k in dict.fromkeys((*checkpoint,*self.values)) if k not in checkpoint or k not in self.values or type(checkpoint[k]) is not type(self.values[k]) or checkpoint[k]!=self.values[k])

    def reserve_capacity(self,count):
        if type(count) is not int or count<0: raise ValueError("Invalid count")
        if count>self.remaining(): raise RuntimeError("Memoization capacity exceeded")
        return self.remaining()-count
