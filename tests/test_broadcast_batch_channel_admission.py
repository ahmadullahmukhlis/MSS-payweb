import pytest
from pyweb.broadcast_channel_pattern_policy import ChannelPolicy
from pyweb.broadcast_batch_channel_admission import authorize_channels
def policy():
    p=ChannelPolicy()
    p.register('user.{id}',lambda user,id:user==id)
    p.register('public',lambda user:True)
    return p

def test_allowed():
    assert authorize_channels(policy(),'1',['user.1'])==('user.1',)

def test_multiple():
    assert authorize_channels(policy(),'1',['public','user.1'])==('public','user.1')

def test_foreign_denied():
    with pytest.raises(PermissionError): authorize_channels(policy(),'1',['user.2'])

def test_mixed_denied():
    with pytest.raises(PermissionError): authorize_channels(policy(),'1',['public','user.2'])

def test_anonymous():
    with pytest.raises(PermissionError): authorize_channels(policy(),None,['public'])

def test_unknown():
    with pytest.raises(PermissionError): authorize_channels(policy(),'1',['unknown'])

def test_duplicate():
    with pytest.raises(ValueError): authorize_channels(policy(),'1',['public','public'])

def test_empty():
    with pytest.raises(ValueError): authorize_channels(policy(),'1',[])

def test_budget():
    with pytest.raises(ValueError): authorize_channels(policy(),'1',['public','user.1'],maximum=1)

def test_scalar_rejected():
    with pytest.raises(ValueError): authorize_channels(policy(),'1','public')
