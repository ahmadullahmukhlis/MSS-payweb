import pytest
from pyweb import validation_network_endpoint as m

def test_strict_endpoint():
    with pytest.raises(ValueError):m.strict_endpoint('127.0.0.1:080')

def test_endpoint_port_ranges():
    assert m.endpoint_port_ranges([(80,81),(82,90)])==((80,90),)

def test_endpoint_networks():
    assert str(m.endpoint_networks(['10.0.0.0/8'])[0])=='10.0.0.0/8'

def test_endpoint_address_kind():
    assert m.endpoint_address_kind('[::ffff:7f00:1]:80')=='loopback'

def test_endpoint_policy():
    assert m.endpoint_policy(networks=['10.0.0.0/8'],ports=[(443,443)])['ports']==((443,443),)

def test_endpoint_policy_decision():
    p=m.endpoint_policy(networks=['10.0.0.0/8'],ports=[(443,443)]);assert m.endpoint_policy_decision('10.1.2.3:80',p)=='port'

def test_endpoint_require_policy():
    p=m.endpoint_policy(networks=['10.0.0.0/8'],ports=[(443,443)]);assert m.endpoint_require_policy('10.1.2.3:443',p)==('10.1.2.3',443)

def test_endpoint_policy_batch():
    p=m.endpoint_policy(networks=['10.0.0.0/8'],ports=[(443,443)]);assert m.endpoint_policy_batch(['10.1.2.3:443','127.0.0.1:443'],p)['127.0.0.1:443']=='address-kind'

def test_endpoint_require_batch():
    p=m.endpoint_policy(networks=['10.0.0.0/8'],ports=[(443,443)])
    with pytest.raises(PermissionError):m.endpoint_require_batch(['10.1.2.3:80'],p)

def test_endpoint_sockaddr():
    p=m.endpoint_policy(networks=['2001:4860::/32'],ports=[(443,443)]);assert m.endpoint_sockaddr('[2001:4860::1]:443',p)==('2001:4860::1',443,0,0)
