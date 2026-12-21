from pyweb.cache_json_codec_adapter import JsonCache

def test_get_field():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert c.get_field('a','x')==1

def test_require_field():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert c.require_field('a','x')==1

def test_get_index():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert (c.put('b',[1,2]) is None) and c.get_index('b',1)==2

def test_put_object():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert (c.put_object('b',{'a':1}) is None) and c.get('b')=={'a':1}

def test_put_array():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert (c.put_array('b',[1]) is None) and c.get('b')==[1]

def test_digest():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert len(c.digest('a'))==64

def test_matches():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert c.matches('a',{'x':1,'y':[2,3]})

def test_select_fields():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert c.select_fields('a',['x'])=={'x':1}

def test_copy():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert (c.copy('a','b') is None) and c.get('a')==c.get('b')

def test_with_budget():
    class Cache:
        def __init__(self): self.data={}
        def put(self,k,v,ttl): self.data[k]=v
        def get(self,k,default=None): return self.data.get(k,default)
        def forget(self,k): return self.data.pop(k,None)
    c=JsonCache(Cache());c.put('a',{'x':1,'y':[2,3]})
    assert c.with_budget(100).max_bytes==100
