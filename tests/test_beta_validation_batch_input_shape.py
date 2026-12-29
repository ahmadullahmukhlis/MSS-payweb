import pytest
from pyweb.validation import Validator


@pytest.mark.parametrize("method", ["validate_batch", "batch_report"])
@pytest.mark.parametrize("value", [None, 42, False, "text", {"name": "Ada"}])
def test_invalid_batch_input_is_rejected(method, value):
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValueError, match="Invalid batch"):
        getattr(validator, method)(value)


def test_batch_accepts_generator_and_reports_indexed_errors():
    validator = Validator({"name": "required|string"})
    assert validator.validate_batch(iter([{"name": "Ada"}])) == [{"name": "Ada"}]
    report = validator.batch_report(iter([{"name": "Ada"}, {}]))
    assert report["valid"] == {0: {"name": "Ada"}}
    assert "name" in report["errors"][1]
    with pytest.raises(ValueError, match="Batch exceeds limit"):
        validator.validate_batch(iter([{}, {}]), maximum=1)
