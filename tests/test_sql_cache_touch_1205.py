from unittest.mock import MagicMock
import pytest
from pyweb.distributed import DatabaseCache

def test_sql_cache_touch(monkeypatch):
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:100)
    db=MagicMock()
    cache=DatabaseCache(db,namespace="tenant")
    with pytest.raises(ValueError):cache.touch("key",ttl=0)
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=1
    assert cache.touch("key",ttl=60)
    params=session.execute.call_args.args[0].compile().params
    assert 160 in params.values() and 100 in params.values()
    assert "tenant:key" in params.values()
    session.execute.return_value.rowcount=0
    assert not cache.touch("key")
