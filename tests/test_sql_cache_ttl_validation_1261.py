from unittest.mock import Mock
import pytest
from pyweb.distributed import DatabaseCache

def test_invalid_ttl_does_not_write():
    db=Mock()
    cache=DatabaseCache(db)
    for ttl in (True,0,-1,1.5,31536001,float("inf")):
        with pytest.raises(ValueError):cache.put("key",1,ttl)
    db.transaction.assert_not_called()
