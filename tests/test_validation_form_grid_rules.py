import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_form_grid_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_row_capacity():
    check(rules.row_capacity(12), [{"row":0,"span":6},{"row":0,"span":6}], [{"row":0,"span":6},{"row":0,"span":7}])


def test_grid_order():
    check(rules.grid_order(), [{"row":0,"span":2},{"row":1,"span":3}], [{"row":0,"span":2},{"row":2,"span":3}])


def test_field_density():
    check(rules.field_density(1), [{"row":0,"span":1},{"row":1,"span":1}], [{"row":0,"span":1},{"row":0,"span":1}])


def test_exact_rows():
    check(rules.exact_rows([0], 12), [{"row":0,"span":4},{"row":0,"span":8}], [{"row":0,"span":4},{"row":1,"span":8}])


def test_responsive_scale():
    check(rules.responsive_scale(12, 4), [{"row":0,"span":6}], [{"row":0,"span":5}])
