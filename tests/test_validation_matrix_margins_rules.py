import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_matrix_margins_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_row_controls():
    check(rules.row_controls([3,7]), [[1,2],[3,4]], [[1,1],[3,4]])


def test_column_controls():
    check(rules.column_controls([4,6]), [[1,2],[3,4]], [[1,1],[3,4]])


def test_balanced_axes():
    check(rules.balanced_axes(), [[2,1],[1,3]], [[2,1],[2,3]])


def test_row_shares():
    check(rules.row_shares(100), [[40,60]], [[120,-20]])


def test_subtotal_column():
    check(rules.subtotal_column(), [[2,4,6]], [[2,4,7]])
