import pytest
from pyweb.validation import Validator,ValidationError

def test_opt_in_multiple_field_errors():
    schema={"name":"string|min:4|uppercase"}
    with pytest.raises(ValidationError) as first:
        Validator(schema).validate({"name":"ab"})
    assert len(first.value.errors["name"])==1
    with pytest.raises(ValidationError) as multiple:
        Validator(schema,stop_on_first=False).validate({"name":"ab"})
    assert len(multiple.value.errors["name"])==2
    assert Validator(schema,stop_on_first=False).validate({"name":"ABCD"})=={"name":"ABCD"}
    with pytest.raises(ValueError):Validator(schema,stop_on_first=1)
