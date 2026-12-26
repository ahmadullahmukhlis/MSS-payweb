import pytest
from ipaddress import ip_network,ip_address
from pyweb.config_cidr_partition import CIDRPartition
def p(): return CIDRPartition("192.0.2.0/24",26)
def test_count():
    assert p().count()==4
    assert CIDRPartition("::/0",128).count()==2**128
def test_width(): assert p().addresses_per_subnet()==64
def test_subnet():
    assert p().subnet(1)==ip_network("192.0.2.64/26")
    with pytest.raises(IndexError): p().subnet(4)
def test_contains(): assert p().contains("192.0.2.255") and not p().contains("::1")
def test_index():
    assert p().index("192.0.2.127")==1
    with pytest.raises(ValueError): p().index("192.0.3.0")
def test_locate(): assert p().locate("192.0.2.128")==ip_network("192.0.2.128/26")
def test_page():
    assert p().page(3,2)==(p().last(),)
    with pytest.raises(ValueError): p().page(0,10001)
def test_first(): assert p().first()==ip_network("192.0.2.0/26")
def test_last(): assert p().last()==ip_network("192.0.2.192/26")
def test_group():
    assert p().group_addresses(["192.0.2.1","192.0.2.65"])=={
        p().subnet(0):(ip_address("192.0.2.1"),),
        p().subnet(1):(ip_address("192.0.2.65"),)}
