import pytest
from pyweb import distributed_broadcast_channel_contract as m
def contract():return m.ChannelContract("orders")

def test_validate_identity():
    with pytest.raises(ValueError):contract().validate_identity("a.b")

def test_private_channel():
    assert contract().private_channel("a")=="private-orders.a"

def test_public_channel():
    assert contract().public_channel("a")=="orders.a"

def test_parse_channel():
    assert contract().parse_channel("private-orders.a")=={"identity":"a","private":True}

def test_matches():
    assert not contract().matches("other.a")

def test_authorize_channel():
    assert not contract().authorize_channel(None,"orders.a",lambda *a:True)

def test_require_channel():
    with pytest.raises(PermissionError):contract().require_channel("u","orders.a",lambda *a:False)

def test_channels():
    assert contract().channels(["a","a","b"],private=False)==("orders.a","orders.b")

def test_authorized_channels():
    assert contract().authorized_channels("a",["a","b"],lambda u,i:u==i)==("private-orders.a",)

def test_with_namespace():
    assert contract().with_namespace("users").public_channel("a")=="users.a"
