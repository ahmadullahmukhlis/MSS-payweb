from pyweb.validation import Validator,Rule
import pytest

def test_boolean_validation_results():
    v=Validator({"name":"required|string"})
    assert v.passes({"name":"Ali"})
    assert v.fails({})
    assert v.fails(None)
    assert not v.fails({"name":"Ali"})
    def broken(value,data):raise RuntimeError("rule failure")
    with pytest.raises(RuntimeError):Validator({"name":[Rule(broken,"bad")]}).passes({"name":"x"})
