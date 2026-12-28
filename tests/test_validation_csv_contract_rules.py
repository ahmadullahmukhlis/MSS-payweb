import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_csv_contract_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_header_order():
    check(rules.header_order(["id","name"]), "id,name\n1,x", "name,id\nx,1")


def test_unique_columns():
    check(rules.unique_columns(["a","b"]), "a,b\n1,x\n1,y", "a,b\n1,x\n1,x")


def test_safe_cells():
    check(rules.safe_cells(), "a\nok", "a\n=1+2")


def test_populated_columns():
    check(rules.populated_columns(["a"]), "a,b\nx,1", "a,b\n,1")


def test_cell_budget():
    check(rules.cell_budget(2), "a\né", "a\néé")
