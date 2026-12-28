import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_page_request_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_page_exists():
    check(rules.page_exists(21), {"page":3,"size":10}, {"page":4,"size":10})


def test_max_scan():
    check(rules.max_scan(20), {"page":2,"size":10}, {"page":3,"size":10})


def test_page_choices():
    check(rules.page_choices((10,25), 100), {"page":2,"size":25}, {"page":2,"size":23})


def test_complete_page():
    check(rules.complete_page(25), {"page":2,"size":10}, {"page":3,"size":10})


def test_contains_index():
    check(rules.contains_index(5), {"page":2,"size":5}, {"page":1,"size":5})
