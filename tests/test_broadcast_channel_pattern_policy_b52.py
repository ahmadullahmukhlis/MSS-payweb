import pytest
from pyweb.broadcast_channel_pattern_policy import ChannelPolicy
def setup():
    p=ChannelPolicy();p.register('orders.{id}',lambda u,id:u==id);return p

def test_allowed():
    assert setup()('1','orders.1')

def test_denied():
    assert not setup()('2','orders.1')

def test_anonymous():
    assert not setup()(None,'orders.1')

def test_literal():
    p=ChannelPolicy();p.register('public',lambda u:True);assert p('x','public')

def test_ambiguous():
    p=setup();p.register('orders.special',lambda u:True);assert not p('special','orders.special')

def test_duplicate_shape():
    p=setup()
    with pytest.raises(ValueError):p.register('orders.{other}',lambda *a:True)

def test_duplicate_parameter():
    with pytest.raises(ValueError):ChannelPolicy().register('{id}.{id}',lambda *a:True)

def test_invalid_pattern():
    with pytest.raises(ValueError):ChannelPolicy().register('orders.*',lambda *a:True)

def test_long_pattern():
    with pytest.raises(ValueError):ChannelPolicy().register('x'*161,lambda *a:True)

def test_strict_result():
    p=ChannelPolicy();p.register('x',lambda u:1);assert not p('u','x')
