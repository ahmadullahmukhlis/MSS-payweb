import pytest
from pyweb import distributed_broadcast_channel_contract as m
def contract():return m.ChannelContract("orders")

def test_validate_identity():
    with pytest.raises(ValueError):m.validate_identity(contract(),"a.b")

def test_parse_channel():
    assert m.parse_channel(contract(),"private-orders.a")=={"identity":"a","private":True}

def test_private_channel():
    assert m.private_channel(contract(),"a")=="private-orders.a"

def test_public_channel():
    assert m.public_channel(contract(),"a")=="orders.a"

def test_require_private_channel():
    with pytest.raises(PermissionError):m.require_private_channel(contract(),"orders.a")

def test_authorize_private():
    assert not m.authorize_private(contract(),None,"private-orders.a",lambda *a:True)

def test_require_authorized():
    assert m.require_authorized(contract(),1,"private-orders.a",lambda *a:True)=="private-orders.a"

def test_channel_batch():
    assert m.channel_batch(contract(),["a","b"])==("private-orders.a","private-orders.b")

def test_publish_private():
    assert m.publish_private(contract(),lambda c,p:(c,p),1,"a",{},policy=lambda *a:True)==("private-orders.a",{})

def test_channel_report():
    assert m.channel_report(contract(),["orders.a"])["public"]==1
