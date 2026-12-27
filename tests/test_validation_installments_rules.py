import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_installments_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_principal():
    check(rules.principal(10), [3,3,4], [3,3,3])


def test_even_split():
    check(rules.even_split(), [4,3,3], [5,3,2])


def test_balloon_limit():
    check(rules.balloon_limit(40), [3,3,4], [2,2,6])


def test_minimum_except_final():
    check(rules.minimum_except_final(5), [5,5,1], [5,1,5])


def test_upfront_share():
    check(rules.upfront_share(2, 60), [4,3,3], [1,2,7])
