from itertools import repeat
import pytest
from pyweb.config_ip_networks import parse_networks,address_in_networks

def test_network_inventory():
    networks=parse_networks(["10.0.0.0/8","10.0.0.0/8","2001:db8::/32"])
    assert len(networks)==2
    assert address_in_networks("2001:db8::1",networks)
    with pytest.raises(ValueError):parse_networks(repeat("10.0.0.0/8"))
