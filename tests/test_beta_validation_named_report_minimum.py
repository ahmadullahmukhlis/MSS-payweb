import pytest
from pyweb.validation import Validator


def test_named_report_minimum():
    validator = Validator({"name": "required|string"})
    assert validator.named_batch_report({"a": {"name": "A"}}, minimum=1)["valid"] == {"a": {"name": "A"}}
    assert validator.named_batch_report({}, minimum=0) == {"valid": {}, "errors": {}}
    with pytest.raises(ValueError, match="minimum"):
        validator.named_batch_report({}, minimum=1)
    with pytest.raises(ValueError, match="minimum"):
        validator.named_batch_report({}, minimum=True)
    with pytest.raises(ValueError, match="minimum"):
        validator.named_batch_report({}, maximum=1, minimum=2)
