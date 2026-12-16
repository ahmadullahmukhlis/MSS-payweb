from unittest.mock import Mock
import pytest
from pyweb.distributed import BroadcastBus

def test_invalid_unicode_broadcast_never_writes():
    db=Mock()
    bus=BroadcastBus(db)
    with pytest.raises(ValueError):bus.publish("updates",{"message":chr(0xd800)})
    db.transaction.assert_not_called()
