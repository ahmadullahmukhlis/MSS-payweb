import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_header_map_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_unique_names():
    check(rules.unique_names(), {"A":"1","B":"2"}, {"A":"1","a":"2"})


def test_byte_budget():
    check(rules.byte_budget(7), {"X":"é"}, {"X":"éé"})


def test_allowed_prefixes():
    check(rules.allowed_prefixes(["x-"]), {"X-App":"v"}, {"Date":"v"})


def test_end_to_end():
    check(rules.end_to_end(), {"Accept":"text/plain"}, {"Connection":"close"})


def test_visible_ascii():
    check(rules.visible_ascii(), {"Title":"OK"}, {"Title":" OK"})
