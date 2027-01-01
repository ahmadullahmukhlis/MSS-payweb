import pytest
from pyweb.validation import Validator


def test_batch_report_minimum():
    validator = Validator({"name": "required|string"})
    assert validator.batch_report(iter([{"name": "A"}]), minimum=1)["valid"] == {0: {"name": "A"}}
    assert validator.batch_report([], minimum=0) == {"valid": {}, "errors": {}}
    with pytest.raises(ValueError, match="minimum"):
        validator.batch_report([], minimum=1)
    with pytest.raises(ValueError, match="minimum"):
        validator.batch_report([], maximum=1, minimum=2)
    with pytest.raises(ValueError, match="minimum"):
        validator.batch_report([], minimum=True)
