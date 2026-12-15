import pytest
from pyweb.validation import Validator,ValidationError

def test_inclusive_date_bounds():
    v=Validator({"day":"required|after_or_equal:2026-01-01|before_or_equal:2026-12-31"})
    for day in ("2026-01-01","2026-12-31","2026-06-01"):
        assert v.validate({"day":day})=={"day":day}
    for day in ("2025-12-31","2027-01-01","2026-02-30"):
        with pytest.raises(ValidationError):v.validate({"day":day})
    with pytest.raises(ValueError):Validator({"day":"date_equals:2026-02-30"})
    assert Validator({"day":"date_equals:2026-01-01"}).validate({"day":"2026-01-01"})=={"day":"2026-01-01"}
