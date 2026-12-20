import pytest
from pyweb.cache_selective_population import selective_population
class Cache:
    def __init__(self,values=None): self.values=dict(values or {}); self.writes=[]
    def get(self,k,d=None): return self.values.get(k,d)
    def put(self,k,v,ttl): self.writes.append((k,v,ttl)); self.values[k]=v
def run(cache,keys,**kw):
    opts=dict(loader=lambda missing:{k:k.upper() for k in missing},ttl_for=lambda k,v:30)
    opts.update(kw)
    return selective_population(cache,keys,**opts)

def test_hits_skip_loader():
    assert run(Cache({'a':1}),['a'],loader=lambda _:pytest.fail('loader')).hits==('a',)

def test_missing_population():
    c=Cache()
    assert run(c,['a']).values=={'a':'A'} and c.writes==[('a','A',30)]

def test_deduplication():
    assert run(Cache(),['a','a']).stored==('a',)

def test_null_is_hit():
    assert run(Cache({'a':None}),['a']).hits==('a',)

def test_bypass():
    c=Cache()
    assert run(c,['a'],ttl_for=lambda *_:None).bypassed==('a',) and not c.writes

def test_per_key_ttl():
    c=Cache()
    run(c,['a','b'],ttl_for=lambda k,v:10 if k=='a' else 20)
    assert [w[2] for w in c.writes]==[10,20]

def test_loader_contract():
    with pytest.raises(ValueError): run(Cache(),['a'],loader=lambda _: {})

def test_invalid_ttl_prevents_writes():
    c=Cache()
    with pytest.raises(ValueError): run(c,['a','b'],ttl_for=lambda k,v:30 if k=='a' else 0)
    assert not c.writes

def test_bounded_keys():
    with pytest.raises(ValueError): run(Cache(),['a','b'],maximum=1)

def test_empty_inventory():
    assert run(Cache(),[],loader=lambda _:pytest.fail('loader')).values=={}
