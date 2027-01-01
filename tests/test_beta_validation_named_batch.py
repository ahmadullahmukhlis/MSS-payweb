import pytest
from pyweb.validation import Validator


def test_named_batch_preserves_record_identifiers():
    validator = Validator({"name": "required|string"})
    result = validator.named_batch_report({"a": {"name": "Alice"}, "b": {}, "c": None})
    assert result["valid"] == {"a": {"name": "Alice"}}
    assert "name" in result["errors"]["b"]
    assert "_payload" in result["errors"]["c"]
    with pytest.raises(ValueError):
        validator.named_batch_report({"a": {}, "b": {}}, maximum=1)
    with pytest.raises(ValueError):
        validator.named_batch_report({"": {}})
