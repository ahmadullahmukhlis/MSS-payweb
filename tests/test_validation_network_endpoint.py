from pyweb.validation_network_endpoint import *

def test_endpoint_format():
    assert endpoint_format('::1',443) == '[::1]:443'


def test_endpoint_parse():
    assert endpoint_parse('[::1]:443') == ('::1',443)


def test_endpoint_normalize():
    assert endpoint_normalize('[0:0:0:0:0:0:0:1]:443') == '[::1]:443'


def test_endpoint_version():
    assert endpoint_version('127.0.0.1:80') == 4


def test_endpoint_loopback():
    assert endpoint_loopback('[::1]:80') == True


def test_endpoint_in_network():
    assert endpoint_in_network('10.1.2.3:80','10.0.0.0/8') == True


def test_endpoint_port_allowed():
    assert endpoint_port_allowed('127.0.0.1:443',{443}) == True


def test_endpoint_same_host():
    assert endpoint_same_host('[::1]:80','[::1]:443') == True


def test_endpoint_replace_port():
    assert endpoint_replace_port('127.0.0.1:80',443) == '127.0.0.1:443'


def test_endpoint_require_networks():
    assert endpoint_require_networks('10.1.2.3:80',['10.0.0.0/8']) == '10.1.2.3:80'
