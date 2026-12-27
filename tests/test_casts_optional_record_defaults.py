import pytest
from pyweb.attribute_casts import record_cast_defaults, integer, nullable

def test_defaults():
    assert record_cast_defaults({"a":"2"},{"a":integer,"b":integer},defaults={"a":"1","b":"3"})=={"a":2,"b":3}
    assert record_cast_defaults({"a":None},{"a":nullable(integer)},defaults={"a":"1"})=={"a":None}

def test_unknown_default():
    with pytest.raises(ValueError):
        record_cast_defaults({},{"a":integer},defaults={"b":1})
