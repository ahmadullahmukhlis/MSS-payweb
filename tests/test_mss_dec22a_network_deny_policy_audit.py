from pyweb import config_ip_networks as m
import pytest
a=['10.0.0.0/24']
d=['10.0.0.0/25']

def test_network_effective_allowlist():
    assert m.network_effective_allowlist(a,d)==('10.0.0.128/25',)

def test_network_policy_document():
    assert m.network_policy_document(a,d)['denied']==tuple(d)

def test_network_policy_from_document():
    assert m.network_policy_from_document(m.network_policy_document(a,d))==m.network_policy_document(a,d)

def test_network_policy_digest():
    assert len(m.network_policy_digest(m.network_policy_document(a,d)))==64

def test_network_effective_changes():
    assert m.network_effective_changes(m.network_policy_document(a),m.network_policy_document(a,d))['removed']==tuple(d)

def test_network_policy_require_restriction():
    assert m.network_policy_require_restriction(m.network_policy_document(a),m.network_policy_document(a,d))['denied']==tuple(d)

def test_network_policy_address_inventory():
    assert m.network_policy_address_inventory(['10.0.0.1','10.0.0.200'],m.network_policy_document(a,d))==(('10.0.0.1',False),('10.0.0.200',True))

def test_network_policy_require_addresses():
    assert m.network_policy_require_addresses(['10.0.0.200'],m.network_policy_document(a,d))==('10.0.0.200',)

def test_network_policy_denial_overlap():
    assert m.network_policy_denial_overlap(m.network_policy_document(a,d))==tuple(d)

def test_network_policy_capacity():
    assert m.network_policy_capacity(m.network_policy_document(a,d))=={'allowed':256,'effective':128,'excluded':128}

def test_expansion_denied():
    with pytest.raises(PermissionError): m.network_policy_require_restriction(m.network_policy_document(a,d),m.network_policy_document(a))
