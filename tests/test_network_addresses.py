import pytest
from pyweb.network_addresses import *

def test_parse_address():
    assert str(parse_address('127.0.0.1'))=='127.0.0.1'

def test_parse_network():
    assert parse_network('10.0.0.0/24').prefixlen==24

def test_normalize_address():
    assert normalize_address('2001:0db8::1')=='2001:db8::1'

def test_normalize_network():
    assert normalize_network('10.0.0.5/24')=='10.0.0.0/24'

def test_address_version():
    assert address_version('::1')==6

def test_in_network():
    assert in_network('10.0.0.3','10.0.0.0/24')

def test_in_any_network():
    assert not in_any_network('10.0.1.3',['10.0.0.0/24'])

def test_is_loopback():
    assert is_loopback('::1')

def test_is_global():
    assert not is_global('127.0.0.1')

def test_overlaps():
    assert overlaps('10.0.0.0/24','10.0.0.0/25')

def test_network_bounds():
    assert network_bounds('10.0.0.0/30')==('10.0.0.0','10.0.0.3')

def test_collapse_networks():
    assert collapse_networks(['10.0.0.0/25','10.0.0.128/25'])==['10.0.0.0/24']
