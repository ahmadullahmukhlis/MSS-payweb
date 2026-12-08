from pyweb.database import Database
from pyweb.services import Cache
from pyweb.cache_transactional_invalidation import invalidate_after_commit

def test_invalidation():
    db=Database("sqlite://")
    c=Cache()
    c.put("k",1)
    with db.transaction() as s:
        invalidate_after_commit(s,c,["k"])
        assert c.get("k")==1
    assert c.get("k") is None
