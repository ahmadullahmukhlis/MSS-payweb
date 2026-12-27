import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_business_calendar_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_working_day():
    check(rules.working_day(["2026-01-01"]), "2026-01-02", "2026-01-01")


def test_first_workday():
    check(rules.first_workday(["2026-01-01"]), "2026-01-02", "2026-01-05")


def test_last_workday():
    check(rules.last_workday(), "2026-01-30", "2026-01-29")


def test_workday_notice():
    check(rules.workday_notice("2026-01-02", 2), "2026-01-06", "2026-01-05")


def test_nth_workday():
    check(rules.nth_workday(3), "2026-01-05", "2026-01-06")
