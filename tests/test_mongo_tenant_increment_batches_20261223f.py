import pytest
from types import SimpleNamespace
from pyweb import mongo_increment as m
from pyweb.mongo_store import Documents
class Collection:
    def __init__(self):self.calls=[]
    def update_one(self,predicate,update):
        self.calls.append((predicate,update));return SimpleNamespace(matched_count=int(predicate['_id']!='t:missing'))
@pytest.fixture
def store():return Documents(Collection(),'t',fields=['amount'])

def test_increment_batch_entries(store):
    with pytest.raises(ValueError):m.increment_batch_entries(store,[('a',0,{'amount':1}),('a',1,{'amount':2})],allowed={'amount'})

def test_increment_batch_digest(store):
    assert len(m.increment_batch_digest(store,[('a',0,{'amount':1})],allowed={'amount'}))==64

def test_increment_batch_authorize(store):
    with pytest.raises(PermissionError):m.increment_batch_authorize([],actor=None,authorize=lambda *a:True)

def test_increment_batch_execute(store):
    r=m.increment_batch_execute(store,[('missing',0,{'amount':1}),('a',0,{'amount':2})],allowed={'amount'},actor='u',authorize=lambda *a:True,stop_on_conflict=True);assert r[1]['status']=='skipped' and len(store.collection.calls)==1

def test_increment_batch_confirmed(store):
    with pytest.raises(ValueError):m.increment_batch_confirmed(store,[('a',0,{'amount':1})],allowed={'amount'},actor='u',authorize=lambda *a:True,expected='bad')

def test_increment_batch_summary(store):
    assert m.increment_batch_summary([{'status':'updated'},{'status':'conflict'}])=={'updated':1,'conflict':1}

def test_increment_batch_conflicts(store):
    assert m.increment_batch_conflicts([{'id':'a','status':'conflict'}])==('a',)

def test_increment_batch_versions(store):
    assert m.increment_batch_versions([{'id':'a','status':'updated','version':2}])=={'a':2}

def test_increment_batch_require_complete(store):
    with pytest.raises(RuntimeError):m.increment_batch_require_complete([{'status':'conflict'}])

def test_increment_batch_preflight(store):
    assert m.increment_batch_preflight(store,[('a',0,{'amount':1})],allowed={'amount'},actor='u',authorize=lambda *a:True)[0]['fields']==('amount',)
