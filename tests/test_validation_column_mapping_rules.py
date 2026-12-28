import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_column_mapping_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_unique_targets():
    check(rules.unique_targets(), {"a":"id","b":"name"}, {"a":"id","b":"ID"})


def test_required_targets():
    check(rules.required_targets(["id"]), {"a":"id"}, {"a":"age"})


def test_per_source():
    check(rules.per_source({"a": ["id"]}), {"a":"id"}, {"a":"age"})


def test_no_chained_renames():
    check(rules.no_chained_renames(), {"a":"id"}, {"a":"id","id":"uid"})


def test_no_path_shadow():
    check(rules.no_path_shadow(), {"a":"u.id","b":"u.name"}, {"a":"u","b":"u.id"})
