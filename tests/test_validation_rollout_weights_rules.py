import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_rollout_weights_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_complete_split():
    check(rules.complete_split(), [{"variant":"a","weight":6000},{"variant":"b","weight":4000}], [{"variant":"a","weight":2000},{"variant":"b","weight":4000}])


def test_control_floor():
    check(rules.control_floor("a", 500), [{"variant":"a","weight":1000}], [{"variant":"a","weight":200}])


def test_change_budget():
    check(rules.change_budget({"a":1000}, 200), [{"variant":"a","weight":900}], [{"variant":"a","weight":500}])


def test_active_variants():
    check(rules.active_variants(2, 4), [{"variant":"a","weight":100},{"variant":"b","weight":100}], [{"variant":"a","weight":100},{"variant":"b","weight":0}])


def test_pinned_variants():
    check(rules.pinned_variants({"a":0}), [{"variant":"a","weight":0}], [{"variant":"a","weight":100}])
