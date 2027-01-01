import pytest
from pyweb.validation import Validator, ValidationError


def test_array_minimum_and_maximum():
    validator = Validator({"name": "required|string"})
    row = {"name": "A"}
    assert validator.validate_array_at({"rows": [row]}, "rows", minimum=1, maximum=1) == [row]
    assert validator.validate_array_at({"rows": []}, "rows") == []
    for rows in ([], [row, row]):
        with pytest.raises(ValidationError) as exc:
            validator.validate_array_at({"rows": rows}, "rows", minimum=1, maximum=1)
        assert "rows" in exc.value.errors


@pytest.mark.parametrize("minimum", [-1, True, 1.5, 3])
def test_invalid_array_minimum(minimum):
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValueError, match="Invalid array minimum"):
        validator.validate_array_at({"rows": []}, "rows", minimum=minimum, maximum=2)


def test_array_minimum_does_not_skip_record_validation():
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValidationError) as exc:
        validator.validate_array_at({"rows": [{}]}, "rows", minimum=1)
    assert "rows.0.name" in exc.value.errors
