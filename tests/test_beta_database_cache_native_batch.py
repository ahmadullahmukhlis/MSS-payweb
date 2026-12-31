import pytest
from pyweb.database import Database
from pyweb.distributed import CacheEntry, DatabaseCache


def test_native_batch_updates_and_inserts_in_one_transaction():
    db = Database("sqlite://")
    try:
        CacheEntry.__table__.create(db.engine)
        cache = DatabaseCache(db, "beta")
        cache.put("existing", 1)
        assert cache.put_many({"existing": 2, "new": 3}) == 2
        assert cache.get_many(["existing", "new"]) == {"existing": 2, "new": 3}
        with pytest.raises(ValueError):
            cache.put_many({"existing": 4, "invalid": float("nan")})
        assert cache.get("existing") == 2
        assert cache.put_many({}) == 0
    finally:
        db.engine.dispose()
