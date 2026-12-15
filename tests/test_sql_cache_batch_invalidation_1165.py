from unittest.mock import MagicMock
import pytest
from pyweb.distributed import DatabaseCache

def test_sql_cache_batch_invalidation():
    db=MagicMock()
    cache=DatabaseCache(db,namespace="tenant")
    assert cache.forget_many([])==0
    with pytest.raises(ValueError):cache.forget_many(["a","a"])
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=2
    assert cache.forget_many(["a","b"])==2
    stmt=session.execute.call_args.args[0]
    assert ["tenant:a","tenant:b"] in stmt.compile().params.values()
