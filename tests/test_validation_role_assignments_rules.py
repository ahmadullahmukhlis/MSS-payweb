import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_role_assignments_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_incompatible_roles():
    check(rules.incompatible_roles([("pay","audit")]), [{"member":"u","role":"pay"},{"member":"v","role":"audit"}], [{"member":"u","role":"pay"},{"member":"u","role":"audit"}])


def test_prerequisites():
    check(rules.prerequisites({"edit":["read"]}), [{"member":"u","role":"edit"},{"member":"u","role":"read"}], [{"member":"u","role":"edit"}])


def test_role_capacity():
    check(rules.role_capacity({"own":1}), [{"member":"a","role":"own"}], [{"member":"a","role":"own"},{"member":"b","role":"own"}])


def test_minimum_owners():
    check(rules.minimum_owners("own", 2), [{"member":"a","role":"own"},{"member":"b","role":"own"}], [{"member":"a","role":"own"},{"member":"a","role":"own"}])


def test_forbid_self_assignment():
    check(rules.forbid_self_assignment("b", ["own"]), [{"member":"a","role":"own"}], [{"member":"b","role":"own"}])
