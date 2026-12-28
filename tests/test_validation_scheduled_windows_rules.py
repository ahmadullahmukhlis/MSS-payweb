import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_scheduled_windows_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_per_resource_overlap():
    check(rules.per_resource_overlap(), [{"resource":"a","start":0,"end":3},{"resource":"b","start":1,"end":2}], [{"resource":"a","start":0,"end":3},{"resource":"a","start":1,"end":2}])


def test_daily_quota():
    check(rules.daily_quota({"a":3}), [{"resource":"a","start":0,"end":3}], [{"resource":"a","start":0,"end":4}])


def test_slot_alignment():
    check(rules.slot_alignment(5), [{"resource":"a","start":0,"end":10}], [{"resource":"a","start":0,"end":7}])


def test_opening_hours():
    check(rules.opening_hours({"a":[(2,6)]}), [{"resource":"a","start":2,"end":5}], [{"resource":"a","start":1,"end":4}])


def test_blocked_periods():
    check(rules.blocked_periods({"a":[(2,5)]}), [{"resource":"a","start":0,"end":2}], [{"resource":"a","start":1,"end":3}])
