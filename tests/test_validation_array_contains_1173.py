import pytest
from pyweb.validation_catalog import RULES,compile_extra

def test_array_contains_validation():
    check=RULES["contains"][1]
    assert check(["admin","editor"],{},"admin,editor")
    assert not check(["admin"],{},"admin,editor")
    assert not check("admin,editor",{},"admin,editor")
    assert compile_extra("contains:admin,editor") is not None
    with pytest.raises(ValueError):compile_extra("contains")
