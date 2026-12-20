import pytest
from pyweb.network_cidr_admission_policy import NetworkAdmission
def policy(**kw):
    return NetworkAdmission(allow=['10.0.0.0/8','2001:db8::/32'],deny=['10.1.0.0/16'],**kw)

def test_ipv4_allow():
    assert policy().permits('10.2.0.1')

def test_deny_priority():
    assert not policy().permits('10.1.0.1')

def test_default_deny():
    assert not policy().permits('192.0.2.1')

def test_ipv6_allow():
    assert policy().permits('2001:db8::1')

def test_invalid_literal():
    assert not policy().permits('example.com')

def test_mapped_default():
    assert not policy().permits('::ffff:10.2.0.1')

def test_mapped_opt_in():
    assert policy(mapped_ipv4=True).permits('::ffff:10.2.0.1')

def test_scoped_rejected():
    assert not policy().permits('2001:db8::1%eth0')

def test_network_budget():
    with pytest.raises(ValueError): policy(maximum=2)

def test_duplicate_rule():
    with pytest.raises(ValueError): NetworkAdmission(allow=['10.0.0.0/8']*2)
