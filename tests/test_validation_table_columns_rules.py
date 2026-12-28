import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_table_columns_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_layout_width():
    check(rules.layout_width(100), [{"field":"id","width":40},{"field":"name","width":60}], [{"field":"id","width":40},{"field":"name","width":80}])


def test_column_widths():
    check(rules.column_widths({"a":(40,80)}), [{"field":"a","width":50}], [{"field":"a","width":30}])


def test_pinned_prefix():
    check(rules.pinned_prefix(["a"]), [{"field":"a","width":30},{"field":"b","width":20}], [{"field":"b","width":20},{"field":"a","width":30}])


def test_visible_groups():
    check(rules.visible_groups([["a","b"]]), [{"field":"a","width":10},{"field":"b","width":10}], [{"field":"a","width":10},{"field":"b","width":0}])


def test_layout_inventory():
    check(rules.layout_inventory(["a","b"]), [{"field":"a","width":20},{"field":"b","width":0}], [{"field":"a","width":20},{"field":"a","width":20}])
