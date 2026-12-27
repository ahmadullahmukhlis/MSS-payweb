import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_projection_policy_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_projection_cost():
    check(rules.projection_cost(["id","name","photo"], {"id": 1, "name": 2, "photo": 5}, 4), "id,name", "photo,id")


def test_inseparable():
    check(rules.inseparable(["id","name","photo"], ["name", "photo"]), "name,photo", "name,id")


def test_exclusive_columns():
    check(rules.exclusive_columns(["id","name","photo"], ["name", "photo"]), "name,id", "name,photo")


def test_requires_context():
    check(rules.requires_context(["id","name","photo"], {"photo": ["id"]}), "photo,id", "photo,name")


def test_field_order():
    check(rules.field_order(["id","name","photo"], ["id", "name", "photo"]), "id,photo", "photo,id")
