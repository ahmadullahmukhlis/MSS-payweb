import pytest
from pyweb.validation import Validator, ValidationError


def test_named_aliases_preserve_record_error_paths():
    validator = Validator({"name": "required|string"})
    aliases = {"full_name": "name"}
    report = validator.named_batch_report({"ok": {"full_name": "Alice"}, "bad": {"full_name": "Alice", "name": "Bob"}}, aliases=aliases)
    assert report["valid"] == {"ok": {"name": "Alice"}}
    assert "_payload" in report["errors"]["bad"]
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_batch({"bad": {"full_name": "Alice", "name": "Bob"}}, aliases=aliases)
    assert "/bad" in exc.value.errors
    with pytest.raises(ValueError):
        validator.named_batch_report({}, aliases={"x": "unknown"})
