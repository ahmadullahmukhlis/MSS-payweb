import pytest
from pyweb.config_byte_quantities import byte_quantity

def test_extended_units():
    assert byte_quantity("2TB") == 2*1000**4
    assert byte_quantity("2TiB") == 2*1024**4
    with pytest.raises(ValueError):
        byte_quantity("9999999999999999999TiB")
