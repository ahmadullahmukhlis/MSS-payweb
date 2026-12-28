import pytest
from pyweb.config_byte_quantities import byte_quantity as parse
def test_quantity():
    assert parse(0)==0
    assert parse("2KiB")==2048
    assert parse("1MiB")==1048576
    assert parse("1GiB")==1073741824
    assert parse("1MB")==1000000
    with pytest.raises(ValueError): parse("1mb")
    with pytest.raises(ValueError): parse(-1)
