from pyweb.database import Database
from pyweb.distributed import CacheEntry,DatabaseCache
from pyweb.database_cache_namespace_pruning import prune_namespace

def test_pruning():
    db=Database("sqlite://")
    CacheEntry.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([CacheEntry(key="a%:one",value="1",expires=10),CacheEntry(key="ab:one",value="2",expires=10),CacheEntry(key="a%:two",value="3",expires=30)])
    assert prune_namespace(DatabaseCache(db,namespace="a%"),clock=lambda:20)==1
    with db.transaction() as s:
        assert s.get(CacheEntry,"ab:one") is not None
        assert s.get(CacheEntry,"a%:two") is not None
