import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_include_policy_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_root_limit():
    check(rules.root_limit(["user","user.photo","user.roles","tags"], 1), "user.photo,user.roles", "user,tags")


def test_explicit_parents():
    check(rules.explicit_parents(["user","user.photo","user.roles","tags"]), "user,user.roles", "user.roles")


def test_leaf_only():
    check(rules.leaf_only(["user","user.photo","user.roles","tags"]), "user.roles,tags", "user,user.roles")


def test_expansion_cost():
    check(rules.expansion_cost(["user","user.photo","user.roles","tags"], {"user": 1, "user.photo": 2, "user.roles": 6}, 4), "user.photo", "user.roles")


def test_branch_width():
    check(rules.branch_width(["user","user.photo","user.roles","tags"], "user", 1), "user,tags", "user.photo,user.roles")
