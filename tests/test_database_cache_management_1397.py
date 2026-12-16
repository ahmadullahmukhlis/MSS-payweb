from unittest.mock import MagicMock
from pyweb.distributed import DatabaseCache

def setup_cache():
    db=MagicMock()
    return DatabaseCache(db,"tenant"),db.transaction.return_value.__enter__.return_value

def test_replace():
    cache,s=setup_cache();s.execute.return_value.rowcount=1
    assert cache.replace("a",1)
    assert "tenant:a" in s.execute.call_args.args[0].compile().params.values()

def test_has_many():
    cache,s=setup_cache();s.scalars.return_value=["tenant:a"]
    assert cache.has_many(["a","b"])=={"a":True,"b":False}

def test_ttl_many(monkeypatch):
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:100)
    cache,s=setup_cache();s.execute.return_value.all.return_value=[("tenant:a",150)]
    assert cache.ttl_many(["a","b"])=={"a":50,"b":None}

def test_touch_many():
    cache,s=setup_cache();s.execute.return_value.rowcount=2
    assert cache.touch_many(["a","b"])==2

def test_active_count():
    cache,s=setup_cache();s.scalar.return_value=3
    assert cache.active_count()==3
    assert "tenant:" in s.scalar.call_args.args[0].compile().params.values()
