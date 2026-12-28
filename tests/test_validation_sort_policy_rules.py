import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_sort_policy_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_stable_tail():
    check(rules.stable_tail(["id","name","created"], "id", True), "name,-id", "-id,name")


def test_index_prefix():
    check(rules.index_prefix(["id","name","created"], ["name", "id"]), "name,id", "id,name")


def test_direction_budget():
    check(rules.direction_budget(["id","name","created"], 1), "name,-created,-id", "name,-created,id")


def test_ascending_only():
    check(rules.ascending_only(["id","name","created"], ["id"]), "-name,id", "name,-id")


def test_precedence():
    check(rules.precedence(["id","name","created"], "created", "id"), "created,id", "id,created")
