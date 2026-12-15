from unittest.mock import MagicMock
from pyweb.distributed import DatabaseCache

def test_shared_cache_ttl(monkeypatch):
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:100.5)
    db=MagicMock()
    cache=DatabaseCache(db,"tenant")
    session=db.transaction.return_value.__enter__.return_value
    session.scalar.side_effect=[105,None,100]
    assert cache.ttl("key")==4.5
    assert cache.ttl("missing") is None
    assert cache.ttl("expired") is None
    stmt=session.scalar.call_args.args[0]
    assert list(stmt.selected_columns.keys())==["expires"]
