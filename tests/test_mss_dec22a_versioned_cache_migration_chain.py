from pyweb import cache_versioned_payload_adapter as m
import pytest
class Cache:
    def __init__(self): self.data={'a':{'schema':1,'data':1},'b':{'schema':3,'data':2}}
    def get(self,k,default=None): return self.data.get(k,default)
    def put(self,k,v,ttl): self.data[k]=v
    def forget(self,k): return self.data.pop(k,None)
def cache(): return m.VersionedPayloadCache(Cache(),2)
steps={1:lambda v:v+1}

def test_payload_schema_document():
    assert m.payload_schema_document({'schema':1,'data':1})['schema']==1

def test_payload_migration_steps():
    assert m.payload_migration_steps(1,2,steps)==(steps[1],)

def test_payload_upgrade_document():
    assert m.payload_upgrade_document({'schema':1,'data':1},2,steps)=={'schema':2,'data':2}

def test_payload_migration_plan():
    assert tuple(m.payload_migration_plan(cache(),['a','b'],steps))==('a',)

def test_payload_migration_preview():
    assert m.payload_migration_preview(cache(),['a'],steps)['a']['data']==2

def test_payload_migration_apply():
    assert _apply()==('a',)

def test_payload_migration_authorized():
    assert _authorized()==('a',)

def test_payload_migration_report():
    assert m.payload_migration_report(cache(),['a','b'],steps)['sources']=={'a':1}

def test_payload_require_current_document():
    assert m.payload_require_current_document(cache().with_version(1),'a')['data']==1

def test_payload_checked_read():
    assert m.payload_checked_read(cache().with_version(1),'a',lambda v:v==1)==1

def _apply():
    from threading import Lock
    c=cache();result=m.payload_migration_apply(c,['a','b'],steps,lock=Lock())
    assert c.get('a')==2 and c.payload_version('b')==3
    return result
def _authorized():
    from threading import Lock
    return m.payload_migration_authorized(cache(),['a'],steps,actor=1,authorize=lambda *v:True,lock=Lock())
