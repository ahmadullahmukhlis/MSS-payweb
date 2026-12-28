import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_invoice_lines_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_subtotal():
    check(rules.subtotal(10), [{"sku":"a","quantity":2,"price":5}], [{"sku":"a","quantity":3,"price":5}])


def test_catalog_price():
    check(rules.catalog_price({"a":5}), [{"sku":"a","quantity":1,"price":5}], [{"sku":"b","quantity":1,"price":5}])


def test_quantity_limits():
    check(rules.quantity_limits({"a":2}), [{"sku":"a","quantity":2,"price":5}], [{"sku":"a","quantity":2,"price":5},{"sku":"a","quantity":1,"price":5}])


def test_uniform_prices():
    check(rules.uniform_prices(), [{"sku":"a","quantity":1,"price":3},{"sku":"a","quantity":2,"price":3}], [{"sku":"a","quantity":1,"price":3},{"sku":"a","quantity":1,"price":4}])


def test_line_cap():
    check(rules.line_cap(10), [{"sku":"a","quantity":2,"price":4}], [{"sku":"a","quantity":3,"price":4}])
