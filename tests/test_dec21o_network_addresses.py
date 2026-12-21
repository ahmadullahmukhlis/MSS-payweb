import pytest
from pyweb import network_addresses as n

def test_prefix(): assert n.prefix_length("10.0.0.0/24") == 24
def test_count(): assert n.address_count("::/120") == 256
def test_subnet(): assert n.is_subnet("10.0.0.0/25","10.0.0.0/24") and not n.is_subnet("::/0","0.0.0.0/0")
def test_supernet(): assert n.common_supernet("10.0.0.0/25","10.0.0.128/25") == "10.0.0.0/24"
def test_split():
    assert n.split_network("10.0.0.0/24",25) == ("10.0.0.0/25","10.0.0.128/25")
    with pytest.raises(ValueError): n.split_network("::/0",64)
def test_exclude(): assert n.exclude_network("10.0.0.0/24","10.0.0.0/25") == ("10.0.0.128/25",)
def test_range(): assert n.range_to_networks("10.0.0.0","10.0.0.3") == ("10.0.0.0/30",)
def test_at(): assert n.address_at("::/126",3) == "::3"
def test_offset():
    assert n.address_offset("10.0.0.0/24","10.0.0.3") == 3
    with pytest.raises(ValueError): n.address_offset("10.0.0.0/24","10.0.1.1")
def test_mapped(): assert n.mapped_ipv4("::ffff:192.0.2.1") == "192.0.2.1" and n.mapped_ipv4("::1") is None
