from pyweb.network_addresses import address_family, address_flags, host_network, network_intersection, network_contains_range, address_distance, address_shift, network_coverage, longest_prefix_match, address_policy

def test_address_family():
    assert address_family("::1")=="ipv6"

def test_address_flags():
    assert address_flags("127.0.0.1")["loopback"]

def test_host_network():
    assert host_network("192.0.2.1")=="192.0.2.1/32"

def test_network_intersection():
    assert network_intersection("10.0.0.0/8","10.1.0.0/16")=="10.1.0.0/16"

def test_network_contains_range():
    assert network_contains_range("10.0.0.0/8","10.0.0.1","10.1.0.0")

def test_address_distance():
    assert address_distance("10.0.0.1","10.0.0.3")==2

def test_address_shift():
    assert address_shift("10.0.0.1",2)=="10.0.0.3"

def test_network_coverage():
    assert network_coverage(["10.0.0.0/8","10.1.0.0/16"])==2**24

def test_longest_prefix_match():
    assert longest_prefix_match("10.1.0.2",["10.0.0.0/8","10.1.0.0/16"])=="10.1.0.0/16"

def test_address_policy():
    assert not address_policy("10.1.0.2",["10.0.0.0/8"],["10.1.0.0/16"])
