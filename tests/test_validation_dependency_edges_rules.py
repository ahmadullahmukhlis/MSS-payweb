import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_dependency_edges_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_acyclic():
    check(rules.acyclic(), [[1,2],[2,3]], [[1,2],[2,1]])


def test_reachable_from():
    check(rules.reachable_from(1), [[1,2],[2,3]], [[1,2],[3,4]])


def test_bounded_fanout():
    check(rules.bounded_fanout(1), [[1,2],[2,3]], [[1,2],[1,3]])


def test_single_parent():
    check(rules.single_parent(), [[1,2],[2,3]], [[1,3],[2,3]])


def test_closed_inventory():
    check(rules.closed_inventory([1, 2, 3]), [[1,2],[1,3]], [[1,2],[2,4]])
