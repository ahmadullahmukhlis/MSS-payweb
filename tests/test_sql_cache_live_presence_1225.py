from unittest.mock import MagicMock
from pyweb.distributed import DatabaseCache

def test_shared_presence_queries_only_live_key(monkeypatch):
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:100)
    db=MagicMock()
    cache=DatabaseCache(db,"tenant")
    session=db.transaction.return_value.__enter__.return_value
    session.scalar.return_value=True
    assert cache.has("null")
    params=session.scalar.call_args.args[0].compile().params
    assert "tenant:null" in params.values() and 100 in params.values()
    session.scalar.return_value=False
    assert not cache.has("missing")
