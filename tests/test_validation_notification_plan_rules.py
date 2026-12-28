import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_notification_plan_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_immediate_primary():
    check(rules.immediate_primary(["sms"]), [{"channel":"sms","delay":0}], [{"channel":"mail","delay":0}])


def test_escalation_delay():
    check(rules.escalation_delay(2), [{"channel":"sms","delay":0},{"channel":"mail","delay":2}], [{"channel":"sms","delay":0},{"channel":"mail","delay":1}])


def test_retry_spacing():
    check(rules.retry_spacing(2), [{"channel":"sms","delay":0},{"channel":"sms","delay":2}], [{"channel":"sms","delay":0},{"channel":"sms","delay":1}])


def test_fallback_diversity():
    check(rules.fallback_diversity(3, 2), [{"channel":"sms","delay":0},{"channel":"mail","delay":2}], [{"channel":"sms","delay":0},{"channel":"sms","delay":2}])


def test_delivery_cost():
    check(rules.delivery_cost({"sms":2}, 3), [{"channel":"sms","delay":0}], [{"channel":"sms","delay":0},{"channel":"sms","delay":1}])
