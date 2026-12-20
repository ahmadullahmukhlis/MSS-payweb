import pytest
from pyweb.config_ip_networks import parse_networks,address_in_networks
def test_networks():
    nets=parse_networks(["10.0.0.0/8","10.0.0.0/8","::1/128"])
    assert len(nets)==2
    assert address_in_networks("10.2.3.4",nets)
    assert address_in_networks("::1",nets)
    assert not address_in_networks("192.0.2.1",nets)
    with pytest.raises(ValueError): parse_networks(["10.1.2.3/8"])
