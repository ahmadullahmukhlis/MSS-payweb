import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_stock_movements_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_never_negative():
    check(rules.never_negative(2), [-2,3], [-3,4])


def test_within_capacity():
    check(rules.within_capacity(3, 5), [2,-1], [3,-1])


def test_closing_balance():
    check(rules.closing_balance(5, 7), [3,-1], [2,-1])


def test_turnover_limit():
    check(rules.turnover_limit(8), [4,-4], [5,-5])


def test_outbound_run():
    check(rules.outbound_run(5), [-3,1,-3], [-3,-3,1])
