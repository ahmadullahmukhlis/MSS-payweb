import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_adjacency_matrix_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_symmetric():
    check(rules.symmetric(), [[0,1],[1,0]], [[0,1],[0,0]])


def test_loop_free():
    check(rules.loop_free(), [[0,1],[0,0]], [[1,1],[0,0]])


def test_degree_limit():
    check(rules.degree_limit(1), [[0,1],[1,0]], [[1,1],[1,0]])


def test_connected_from():
    check(rules.connected_from(), [[0,1],[0,0]], [[0,0],[1,0]])


def test_forward_edges():
    check(rules.forward_edges(), [[0,1],[0,0]], [[0,1],[1,0]])
