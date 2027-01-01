import pytest
from pyweb.validation import Validator


def test_named_defaults_follow_alias_normalization():
    validator = Validator({"name": "required|string"})
    report = validator.named_batch_report(
        {"missing": {}, "explicit": {"full_name": "Alice"},
         "collision": {"name": "Bob", "full_name": "Alice"}},
        aliases={"full_name": "name"}, defaults={"name": "Default"})
    assert report["valid"] == {"missing": {"name": "Default"}, "explicit": {"name": "Alice"}}
    assert "_payload" in report["errors"]["collision"]
    assert validator.validate_named_at({"rows":{"one":{}}}, "rows", defaults={"name":"D"}) == {"one":{"name":"D"}}
    with pytest.raises(ValueError, match="Invalid validation defaults"):
        validator.validate_named_batch({}, defaults={"unknown": 1})
