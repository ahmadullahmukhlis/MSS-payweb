from pyweb.database import Database
from pyweb.database_pool_observability import pool_snapshot

def test_snapshot():
    db=Database("sqlite://")
    assert pool_snapshot(db)["type"]=="StaticPool"
