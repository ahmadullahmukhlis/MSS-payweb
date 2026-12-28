import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_duration_plan_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_elapsed_cap():
    check(rules.elapsed_cap(60), ["PT30S","PT30S"], ["PT1M","PT0.1S"])


def test_step_resolution():
    check(rules.step_resolution(0.25), ["PT0.25S","PT1S"], ["PT0.1S"])


def test_stage_bounds():
    check(rules.stage_bounds([(30,90),(1,5)]), ["PT1M","PT3S"], ["PT3S","PT1M"])


def test_increasing_waits():
    check(rules.increasing_waits(), ["PT1S","PT1M"], ["PT60S","PT1M"])


def test_deadline_reserve():
    check(rules.deadline_reserve(70, 10), ["PT1M"], ["PT61S"])
