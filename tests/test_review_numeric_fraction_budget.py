import pytest
from pyweb.validation_numeric import within_tolerance,step_from

def test_fraction_budget():
    with pytest.raises(ValueError):within_tolerance("1e10001","0","1")
    with pytest.raises(ValueError):step_from("1","0","1e-10001")
    assert within_tolerance("1.01","1",".01")
    assert step_from("1.25","1",".25")
