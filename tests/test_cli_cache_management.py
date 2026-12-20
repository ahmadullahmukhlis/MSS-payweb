import json
from io import StringIO
import pytest
from pyweb.database import Database
from pyweb.distributed import DatabaseCache, CacheEntry
from pyweb.cli_cache_management import cache_inventory, cache_operation

@pytest.fixture
def db():
    db=Database("sqlite://")
    CacheEntry.__table__.create(db.engine)
    yield db
    db.engine.dispose()

def test_namespace_inventory(db):
    cache=DatabaseCache(db,"a")
    cache.put("one","secret")
    DatabaseCache(db,"ab").put("two","other")
    assert cache_inventory(cache)=={"namespace":"a","active":1,"expired":0,"total":1}

def test_clear_requires_confirmation(db):
    cache=DatabaseCache(db,"a")
    cache.put("one",1)
    other=DatabaseCache(db,"ab")
    other.put("one",2)
    with pytest.raises(ValueError):cache_operation(db,"clear",namespace="a")
    assert cache.has("one")
    out=StringIO()
    assert cache_operation(db,"clear",namespace="a",confirmed=True,as_json=True,stream=out)==0
    assert json.loads(out.getvalue())["removed"]==1
    assert not cache.has("one") and other.has("one")

def test_bounded_prune(db):
    with db.transaction() as session:
        session.add_all([CacheEntry(key="a:one",value="1",expires=0),CacheEntry(key="a:two",value="2",expires=0),CacheEntry(key="ab:one",value="3",expires=0)])
    out=StringIO()
    cache_operation(db,"prune",namespace="a",limit=1,as_json=True,stream=out)
    assert json.loads(out.getvalue())=={"namespace":"a","removed":1,"more":True}
    assert cache_inventory(DatabaseCache(db,"ab"))["expired"]==1
