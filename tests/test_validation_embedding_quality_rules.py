import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_embedding_quality_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_unit_length():
    check(rules.unit_length(), [0.6,0.8], [1,1])


def test_component_energy():
    check(rules.component_energy(0.6), [1,1], [1,0])


def test_active_dimensions():
    check(rules.active_dimensions(2), [1,0,1], [0,1,0])


def test_minimum_spread():
    check(rules.minimum_spread(0.1), [-1,1], [1,1])


def test_mean_bias():
    check(rules.mean_bias(0.1), [-1,1], [1,1])
