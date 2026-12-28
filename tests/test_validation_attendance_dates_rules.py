import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_attendance_dates_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_maximum_streak():
    check(rules.maximum_streak(1), ["2024-01-01","2024-01-03"], ["2024-01-01","2024-01-02"])


def test_weekly_cap():
    check(rules.weekly_cap(1), ["2024-01-01","2024-01-08"], ["2024-01-01","2024-01-03"])


def test_working_dates():
    check(rules.working_dates([0,1], ["2024-01-02"]), ["2024-01-01"], ["2024-01-02"])


def test_minimum_per_month():
    check(rules.minimum_per_month(2), ["2024-01-01","2024-01-03"], ["2024-01-01","2024-01-01"])


def test_full_weeks():
    check(rules.full_weeks(), ["2024-01-01","2024-01-02","2024-01-03","2024-01-04","2024-01-05","2024-01-06","2024-01-07"], ["2024-01-01"])
