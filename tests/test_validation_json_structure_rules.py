import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_json_structure_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_node_budget():
    check(rules.node_budget(3), "{\"x\":[1]}", "{\"x\":[1,2]}")


def test_array_width():
    check(rules.array_width(1), "{\"a\":[[1]]}", "{\"a\":[[1,2]]}")


def test_text_budget():
    check(rules.text_budget(3), "{\"v\":\"é\"}", "{\"v\":\"éé\"}")


def test_forbidden_keys():
    check(rules.forbidden_keys(["secret"]), "{\"a\":{\"id\":1}}", "{\"a\":[{\"secret\":1}]}")


def test_unique_folded_keys():
    check(rules.unique_folded_keys(), "{\"x\":{\"A\":1}}", "{\"x\":{\"A\":1,\"a\":2}}")
