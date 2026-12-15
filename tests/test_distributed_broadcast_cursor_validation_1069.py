from unittest.mock import Mock
import pytest
from pyweb.distributed import BroadcastBus

def test_invalid_cursor_rejected_before_database_access():
    db=Mock();bus=BroadcastBus(db)
    for args in ({"after":True},{"after":2**63},{"limit":True},{"limit":101}):
        with pytest.raises(ValueError):bus.poll("channel",**args)
    for channel in ("",123,"bad\x00channel"):
        with pytest.raises(ValueError):bus.poll(channel)
        with pytest.raises(ValueError):bus.publish(channel,{})
    db.transaction.assert_not_called()
