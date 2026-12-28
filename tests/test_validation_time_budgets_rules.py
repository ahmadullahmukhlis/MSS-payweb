import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_time_budgets_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_minimum_rest():
    check(rules.minimum_rest(2), [[0,3],[5,7]], [[0,3],[4,7]])


def test_paid_duration():
    check(rules.paid_duration(4, 6), [[0,3],[5,7]], [[0,4],[5,8]])


def test_duty_span():
    check(rules.duty_span(7), [[1,3],[6,8]], [[0,2],[6,8]])


def test_continuous_duty():
    check(rules.continuous_duty(5, 2), [[0,4],[6,9]], [[0,4],[5,9]])


def test_night_minutes():
    check(rules.night_minutes(0, 5, 3), [[0,2],[5,8]], [[0,4],[5,8]])
