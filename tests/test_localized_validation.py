import pytest
from pyweb.localized_validation import (
    required, string, integer, boolean, min_length, max_length,
    minimum, maximum, one_of, pattern, nullable, validate,
)

@pytest.mark.parametrize("rule,good,bad", [
    (required(), "x", None), (string(), "x", 1),
    (integer(), 1, True), (boolean(), False, 0),
    (min_length(2), "ab", "a"), (max_length(2), "ab", "abc"),
    (minimum(2), 2, 1), (maximum(2), 2, 3),
    (one_of(["a"]), "a", "b"), (pattern("[a-z]+"), "abc", "a1"),
    (nullable(integer()), None, "1"),
])
def test_rules(rule, good, bad):
    assert rule.check(good)
    assert not rule.check(bad)

def test_localized_errors():
    assert validate({}, {"name": [required()]}, {"required": "Required field"}) == {"name": ["Required field"]}
    assert validate({"name": "ok"}, {"name": [required()]}) == {}
