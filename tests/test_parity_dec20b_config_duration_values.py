import pytest
from pyweb.config_duration_values import compound_duration_seconds

def test_compound():
    assert compound_duration_seconds("1d2h30m")==95400
    for value in ("1m2h","1h1h","366d",""):
        with pytest.raises(ValueError):
            compound_duration_seconds(value)
