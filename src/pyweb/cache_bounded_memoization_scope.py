class MemoScope:
    def __init__(self,*,limit=128):
        if type(limit) is not int or not 1<=limit<=4096:raise ValueError("Invalid limit")
        self.limit=limit
        self.values={}
    def remember(self,key,load):
        if key in self.values:return self.values[key]
        if len(self.values)>=self.limit:raise RuntimeError("Memoization capacity exceeded")
        value=load()
        self.values[key]=value
        return value
    def forget(self,key):self.values.pop(key,None)
    def clear(self):self.values.clear()

    def contains(self,key):
        return key in self.values

    def get(self,key,default=None):
        return self.values.get(key,default)

    def remaining(self):
        return self.limit-len(self.values)

    def keys(self):
        return tuple(self.values)

    def remember_many(self,loaders):
        if not isinstance(loaders,dict) or any(not callable(v) for v in loaders.values()):raise ValueError("Invalid loaders")
        missing=[k for k in loaders if k not in self.values]
        if len(missing)>self.remaining():raise RuntimeError("Memoization capacity exceeded")
        staged={k:loaders[k]() for k in missing}
        if len(set(staged)-self.values.keys())>self.remaining():raise RuntimeError("Memoization capacity exceeded")
        self.values.update(staged)
        return {k:self.values[k] for k in loaders}

    def forget_many(self,keys):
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
