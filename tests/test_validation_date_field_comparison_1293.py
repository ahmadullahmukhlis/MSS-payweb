from pyweb.validation import Validator

def test_cross_field_dates():
    validator=Validator({"start":"required|date","end":"required|after_or_equal_field:start"})
    assert validator.passes({"start":"2026-01-01","end":"2026-01-01"})
    assert validator.passes({"start":"2026-01-01","end":"2026-01-02"})
    assert validator.fails({"start":"2026-01-02","end":"2026-01-01"})
    assert validator.fails({"end":"2026-01-01"})
    assert validator.fails({"start":"invalid","end":"2026-01-01"})
    assert Validator({"end":"after_field:start"}).fails({"start":"2026-01-01","end":"2026-01-01"})
