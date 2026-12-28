import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_locale_bundle_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_required_locales():
    check(rules.required_locales(["en","ps"]), {"en":"Hello","ps":"سلام"}, {"en":"Hello","ps":" "})


def test_placeholder_parity():
    check(rules.placeholder_parity(), {"en":"Hello :name","ps":"سلام :name"}, {"en":"Hi :name","ps":"سلام"})


def test_unique_tags():
    check(rules.unique_tags(), {"en-US":"Hi","en":"Hi"}, {"en-US":"Hi","en_US":"Hi"})


def test_plural_forms():
    check(rules.plural_forms({"en": 2}), {"en":"one|many"}, {"en":"one|"})


def test_regional_fallback():
    check(rules.regional_fallback(), {"en":"Hi","en-US":"Hello"}, {"en-US":"Hello"})
