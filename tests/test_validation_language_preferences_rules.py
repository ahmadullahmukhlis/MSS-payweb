import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_language_preferences_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_unique_languages():
    check(rules.unique_languages(), "en,fr", "en,EN")


def test_preferred_locale():
    check(rules.preferred_locale(["en"]), "en,fr;q=0.5", "fr,en;q=0.1")


def test_wildcard_fallback():
    check(rules.wildcard_fallback(), "en,*;q=0.2", "*,en;q=0.2")


def test_base_language():
    check(rules.base_language("en", 0.5), "en-US", "en-US;q=0.1")


def test_region_budget():
    check(rules.region_budget(1), "en-US,en-GB", "en,fr")
