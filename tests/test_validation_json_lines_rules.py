import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_json_lines_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_uniform_columns():
    check(rules.uniform_columns(), "{\"x\":1}\n{\"x\":2}", "{\"x\":1}\n{\"a\":2}")


def test_sequence_column():
    check(rules.sequence_column("i", 1), "{\"i\":1}\n{\"i\":2}", "{\"i\":1}\n{\"i\":3}")


def test_row_limit():
    check(rules.row_limit(1), "{\"a\":1}", "{}\n{}")


def test_column_types():
    check(rules.column_types({"id": int}), "{\"id\":1}", "{\"id\":\"1\"}")


def test_single_partition():
    check(rules.single_partition("t"), "{\"t\":\"a\"}\n{\"t\":\"a\"}", "{\"t\":\"a\"}\n{\"t\":\"b\"}")
