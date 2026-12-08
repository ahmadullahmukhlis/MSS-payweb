import pytest
from pyweb.distributed_broadcast_channel_contract import ChannelContract
def test_channel():
    c=ChannelContract("orders")
    assert c.channel("42")=="private-orders.42"
    assert not c.authorize(1,"42",lambda a,i:1)
    with pytest.raises(ValueError):c.channel("a.*")
