import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_class_probabilities_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_simplex():
    check(rules.simplex(2), [0.2,0.8], [0.4,0.8])


def test_decision_margin():
    check(rules.decision_margin(0.3), [0.8,0.2], [0.5,0.5])


def test_top_mass():
    check(rules.top_mass(2, 0.85), [0.7,0.2,0.1], [0.4,0.3,0.3])


def test_entropy_limit():
    check(rules.entropy_limit(0.5), [1,0], [0.5,0.5])


def test_expected_class():
    check(rules.expected_class(0), [0.7,0.3], [0.4,0.6])
