from unittest.mock import MagicMock
from pyweb.distributed import DatabaseCache

def setup():
    db=MagicMock()
    return DatabaseCache(db,"tenant"),db.transaction.return_value.__enter__.return_value

def test_expired_count():
    cache,s=setup();s.scalar.return_value=2
    assert cache.expired_count()==2
    assert "expires <=" in str(s.scalar.call_args.args[0])

def test_active_page():
    cache,s=setup();s.scalars.return_value=["tenant:a","tenant:b"]
    assert cache.active_keys_page(limit=1)=={"keys":["a"],"next_cursor":"a"}
    assert "expires >" in str(s.scalars.call_args.args[0])

def test_expired_page():
    cache,s=setup();s.scalars.return_value=["tenant:b"]
    assert cache.expired_keys_page(after="a")=={"keys":["b"],"next_cursor":None}
    assert "tenant:a" in s.scalars.call_args.args[0].compile().params.values()

def test_missing():
    cache,s=setup();s.scalars.return_value=["tenant:a"]
    assert cache.missing_keys(["a","b"])==["b"]

def test_present():
    cache,s=setup();s.scalars.return_value=["tenant:a"]
    assert cache.present_keys(["a","b"])==["a"]
