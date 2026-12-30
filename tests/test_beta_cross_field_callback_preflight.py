import pytest
from pyweb.validation import Validator,ValidationError,cross_field_callback,cross_field_distinct


def test_callback_schema_validated_before_creation():
    rules={"distinct":cross_field_distinct(["first","second"])}
    with pytest.raises(TypeError,match="Expected Validator"):
        cross_field_callback(object(),rules)
    validator=Validator({"first":"required|string","second":"required|string"})
    callback=cross_field_callback(validator,rules)
    assert callback({"first":"Ada","second":"Bob"})=={"first":"Ada","second":"Bob"}
    with pytest.raises(ValidationError) as exc:
        callback({"first":"Ada","second":"Ada"})
    assert exc.value.errors=={"first":["Values must be distinct"]}


def test_distinct_rule_supports_unhashable_values():
    spec=cross_field_distinct(["a","b","c"])
    assert spec["check"]({"a":[1],"b":[2],"c":[3]})
    assert not spec["check"]({"a":[1],"b":[2],"c":[1]})
