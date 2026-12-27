import pytest
from pyweb.validation import Validator

@pytest.mark.parametrize("rule,value,expected", [
    ("min_utf8_bytes:4", "éé", True), ("min_utf8_bytes:5", "éé", False),
    ("exact_utf8_bytes:4", "éé", True), ("exact_utf8_bytes:3", "éé", False),
    ("exact_utf8_bytes:0", "", True), ("min_utf8_bytes:0", "", True),
    ("min_utf8_bytes:0", "\ud800", False), ("exact_utf8_bytes:3", 123, False),
])
def test_byte_rule(rule, value, expected):
    assert Validator({"value": [rule]}).passes({"value": value}) is expected

@pytest.mark.parametrize("rule", ["min_utf8_bytes:-1", "exact_utf8_bytes:bad", "min_utf8_bytes"])
def test_invalid_rule(rule):
    with pytest.raises(ValueError):
        Validator({"value": [rule]})
