import pytest
from pyweb.validation import Validator, Rule

@pytest.mark.parametrize("schema", ["required|required", "nullable|nullable", "present|present", "bail|bail", "required_without:a,a"])
def test_ambiguous_schema(schema):
    with pytest.raises(ValueError):
        Validator({"x":schema})

@pytest.mark.parametrize("result", [1, "yes", None])
def test_callback_must_return_bool(result):
    with pytest.raises(TypeError):
        Validator({"x":[Rule(lambda v,d:result,"bad")]}).validate({"x":1})

def test_boolean_callback_passes():
    assert Validator({"x":[Rule(lambda v,d:True,"bad")]}).passes({"x":1})

def test_boolean_callback_fails():
    assert Validator({"x":[Rule(lambda v,d:False,"bad")]}).errors_for({"x":1}) == {"x":["bad"]}
