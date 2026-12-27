import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_retry_delays_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_elapsed_budget():
    check(rules.elapsed_budget(10, 2), [1,3], [1,4])


def test_capped_exponential():
    check(rules.capped_exponential(2, 5), [2,4,5], [2,4,8])


def test_no_acceleration():
    check(rules.no_acceleration(), [1,3,3], [1,3,2])


def test_minimum_cooldown():
    check(rules.minimum_cooldown(2, 5), [1,4,6], [1,3,7])


def test_burst_limit():
    check(rules.burst_limit(2, 5), [3,3,3], [3,3,1])
