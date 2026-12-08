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
