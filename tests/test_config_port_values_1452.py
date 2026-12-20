import pytest
from pyweb.config_port_values import parse_port,port_range
def test_ports():
    assert parse_port("8080")==8080
    assert parse_port(0,allow_zero=True)==0
    assert list(port_range(80,82))==[80,81,82]
    with pytest.raises(ValueError): parse_port(True)
    with pytest.raises(ValueError): port_range(1,65535)
