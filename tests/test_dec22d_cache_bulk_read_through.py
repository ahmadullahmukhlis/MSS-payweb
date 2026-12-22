from pyweb.cache_bulk_read_through import *

def test_feature_1():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert async_bulk_keys(B,['a','a'])==('a',)

def test_feature_2():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert async_bulk_ttl(60)==60

def test_feature_3():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert async_bulk_lookup(B,['a'])['missing']==('a',)

def test_feature_4():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_call(lambda k:{x:1 for x in k},('a',)))=={'a':1}

def test_feature_5():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_validate({'a':1},('a',),lambda k,v:True))=={'a':1}

def test_feature_6():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_load(B,['a'],lambda ks:{k:1 for k in ks},validate=lambda *_:True))=={'a':1}

def test_feature_7():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_refresh(B,['a'],lambda ks:{k:2 for k in ks},validate=lambda *_:True))=={'a':2}

def test_feature_8():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_authorized(B,['a'],lambda ks:{k:1 for k in ks},actor=1,authorize=lambda *_:True,validate=lambda *_:True))=={'a':1}

def test_feature_9():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_timeout(B,['a'],lambda ks:{k:1 for k in ks},seconds=1,validate=lambda *_:True))=={'a':1}

def test_feature_10():
    import asyncio
    run=asyncio.run
    class Cache:
        def __init__(self):self.rows={}
        def get(self,k,d=None):return self.rows.get(k,d)
        def put(self,k,v,ttl):self.rows[k]=v
    B=BulkCache(Cache())
    assert run(async_bulk_report(B,['a'],lambda ks:{k:1 for k in ks},validate=lambda *_:True))['count']==1
