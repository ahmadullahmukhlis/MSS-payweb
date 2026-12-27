import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_shift_clock_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_in_shift():
    check(rules.in_shift("22:00", "06:00"), "00:30", "06:00")


def test_slot_grid():
    check(rules.slot_grid("23:45", 30), "00:15", "00:10")


def test_minimum_break():
    check(rules.minimum_break("22:00", 480), "06:00", "05:59")


def test_fits_before_close():
    check(rules.fits_before_close("20:00", "02:00", 30), "01:30", "01:45")


def test_outside_blackouts():
    check(rules.outside_blackouts([("23:00", "01:00"), ("09:00", "10:00")]), "12:00", "00:15")
