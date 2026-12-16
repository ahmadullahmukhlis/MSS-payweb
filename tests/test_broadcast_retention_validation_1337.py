from unittest.mock import Mock
import pytest
from pyweb.distributed import BroadcastBus

def test_invalid_retention_does_not_delete():
    db=Mock()
    bus=BroadcastBus(db)
    for value in (True,0,-1,1.5,float("nan"),31536001):
        with pytest.raises(ValueError):bus.prune(value)
    db.transaction.assert_not_called()
