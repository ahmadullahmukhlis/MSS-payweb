from pyweb.cache_versioned_keys import VersionedCache
class Fake:
    def __init__(self): self.values={}
    def get(self,k,d=None): return self.values.get(k,d)
    def put(self,k,v,ttl=60): self.values[k]=v
    def forget(self,k): self.values.pop(k,None)

from pyweb.cache_versioned_keys import version_chain, version_lookup, version_promote, version_inventory, version_missing, version_compare, version_promotion_plan, version_promote_many, version_invalidate_many, version_rollout_report

def test_version_chain():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert len(version_chain(c,['1','2']))==2


def test_version_lookup():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_lookup(c,'x',['1'])['value']==7


def test_version_promote():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_promote(c.with_version('2'),'x',['1'])


def test_version_inventory():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_inventory(c,['x'],['1','2'])=={'x':('1',)}


def test_version_missing():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_missing(c,['y'],['1'])==('y',)


def test_version_compare():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_compare(c,['x'],'1','2')['left_only']==('x',)


def test_version_promotion_plan():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_promotion_plan(c.with_version('2'),['x'],'1')==('x',)


def test_version_promote_many():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_promote_many(c.with_version('2'),['x'],'1')==('x',)


def test_version_invalidate_many():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_invalidate_many(c,['x'],['1'],confirmed=True)=={'1':1}


def test_version_rollout_report():
    c=VersionedCache(Fake(),'n','1');c.put('x',7)
    assert version_rollout_report(c.with_version('2'),['x'],'1')['promotion_count']==1
