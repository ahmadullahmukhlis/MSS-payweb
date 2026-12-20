import pytest
from pyweb.config_port_values import parse_port

def test_zero_policy():
    assert parse_port("0",allow_zero=True)==0
    with pytest.raises(ValueError):
        parse_port(0,allow_zero=1)
    with pytest.raises(ValueError):
        parse_port(0)
