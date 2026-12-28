import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_filter_clauses_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_permitted_operators():
    check(rules.permitted_operators({"id":["eq"]}), [{"field":"id","operator":"eq"}], [{"field":"id","operator":"like"}])


def test_no_negated_pair():
    check(rules.no_negated_pair({"eq":"ne"}), [{"field":"id","operator":"eq"}], [{"field":"id","operator":"eq"},{"field":"id","operator":"ne"}])


def test_cost_ceiling():
    check(rules.cost_ceiling({"eq":1,"like":4}, 4), [{"field":"id","operator":"eq"}], [{"field":"id","operator":"eq"},{"field":"name","operator":"like"}])


def test_complete_ranges():
    check(rules.complete_ranges({"min":["max"]}), [{"field":"n","operator":"min"},{"field":"n","operator":"max"}], [{"field":"n","operator":"min"}])


def test_indexed_anchor():
    check(rules.indexed_anchor(["id"]), [{"field":"id","operator":"eq"}], [{"field":"name","operator":"like"}])
