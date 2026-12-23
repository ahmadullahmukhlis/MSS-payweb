import pytest
from pyweb import network_addresses as n

def test_address_integer():
    assert n.address_integer('0.0.0.1')==1

def test_integer_address():
    assert n.integer_address(1,6)=='::1'

def test_network_mask():
    assert n.network_mask('192.0.2.0/24')=='255.255.255.0'

def test_network_hostmask():
    assert n.network_hostmask('192.0.2.0/24')=='0.0.0.255'

def test_network_supernet():
    assert n.network_supernet('192.0.2.0/24',23)=='192.0.2.0/23'

def test_matching_networks():
    assert n.matching_networks('192.0.2.2',['192.0.2.0/24','::/0'])==('192.0.2.0/24',)

def test_longest_prefix_match():
    assert n.longest_prefix_match('192.0.2.2',['192.0.0.0/16','192.0.2.0/24'])=='192.0.2.0/24'

def test_network_intersection():
    assert n.network_intersection('192.0.0.0/16','192.0.2.0/24')=='192.0.2.0/24'

def test_network_host_count():
    assert n.network_host_count('192.0.2.0/24')==254

def test_address_policy_report():
    assert n.address_policy_report('::1')['loopback'] is True
