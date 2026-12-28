import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_template_fields_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_variable_contract():
    check(rules.variable_contract(["first"], ["first","last"]), "Hi $first", "Hi $last")


def test_variable_groups():
    check(rules.variable_groups([["amount","unit"]]), "$amount $unit", "$amount")


def test_prefix_policy():
    check(rules.prefix_policy("user_"), "$user_id", "$id")


def test_repeat_limit():
    check(rules.repeat_limit(1), "$a $$", "$a ${a}")


def test_render_budget():
    check(rules.render_budget({"x": 5}, 8), "Hi $x", "Hello $x")
