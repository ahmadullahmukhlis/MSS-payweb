import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_select_options_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_group_sizes():
    check(rules.group_sizes({"x":1}), [{"group":"x","key":"a"}], [{"group":"x","key":"a"},{"group":"x","key":"b"}])


def test_single_group_per_key():
    check(rules.single_group_per_key(), [{"group":"x","key":"a"},{"group":"y","key":"b"}], [{"group":"x","key":"a"},{"group":"y","key":"a"}])


def test_grouped_order():
    check(rules.grouped_order(), [{"group":"x","key":"a"},{"group":"y","key":"b"}], [{"group":"x","key":"a"},{"group":"y","key":"b"},{"group":"x","key":"c"}])


def test_selected_available():
    check(rules.selected_available(["a"]), [{"group":"x","key":"a"}], [{"group":"x","key":"b"}])


def test_group_membership():
    check(rules.group_membership({"x":["a"]}), [{"group":"x","key":"a"}], [{"group":"y","key":"a"}])
