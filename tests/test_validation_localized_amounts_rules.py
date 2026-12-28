import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_localized_amounts_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_amount_total():
    check(rules.amount_total("13", "arabext"), ["۱۲.۵۰","۰.۵۰"], ["۱۲.۵۰","۰.۵۱"])


def test_settlement_grid():
    check(rules.settlement_grid("0.05"), ["1.25","0.50"], ["1.24"])


def test_minor_precision():
    check(rules.minor_precision(2, "arab"), ["١.٢٣"], ["١.٢٣٠"])


def test_signed_balance():
    check(rules.signed_balance(), ["0.1","0.2","-0.3"], ["0.1","-0.2"])


def test_gross_ceiling():
    check(rules.gross_ceiling("4"), ["2.5","-1.5"], ["2.5","-2.5"])
