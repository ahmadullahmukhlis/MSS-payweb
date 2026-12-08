from pyweb.database import Database
from pyweb.services import Cache
from pyweb.cache_transactional_invalidation_plan import invalidate_after_commit
def test_invalidation():
    db=Database("sqlite://")
    cache=Cache()
    cache.put("a",1)
    with db.transaction() as s:invalidate_after_commit(s,cache,["a"])
    assert cache.get("a") is None
    cache.put("a",2)
    try:
        with db.transaction() as s:
            invalidate_after_commit(s,cache,["a"])
            raise ValueError()
    except ValueError:pass
    assert cache.get("a")==2
