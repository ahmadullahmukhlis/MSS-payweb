import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_meter_samples_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_sampling_gap():
    check(rules.sampling_gap(3), [[1,3],[4,5]], [[1,3],[5,5]])


def test_reset_budget():
    check(rules.reset_budget(1), [[1,5],[2,3]], [[1,5],[2,3],[3,0]])


def test_rate_ceiling():
    check(rules.rate_ceiling(2), [[1,5],[3,9]], [[1,5],[2,9]])


def test_net_increase():
    check(rules.net_increase(2, 5), [[1,5],[3,9]], [[1,5],[3,3]])


def test_flatline_limit():
    check(rules.flatline_limit(2), [[1,4],[2,4],[4,5]], [[1,4],[2,4],[4,4]])
