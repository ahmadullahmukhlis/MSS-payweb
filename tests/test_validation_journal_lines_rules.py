import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_journal_lines_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_balanced():
    check(rules.balanced(), [{"account":"a","debit":5,"credit":0},{"account":"b","debit":0,"credit":5}], [{"account":"a","debit":5,"credit":0},{"account":"b","debit":0,"credit":4}])


def test_one_sided():
    check(rules.one_sided(), [{"account":"a","debit":2,"credit":0}], [{"account":"a","debit":2,"credit":1}])


def test_distinct_sides():
    check(rules.distinct_sides(), [{"account":"a","debit":1,"credit":0},{"account":"b","debit":0,"credit":1}], [{"account":"a","debit":1,"credit":0},{"account":"a","debit":0,"credit":1}])


def test_account_limits():
    check(rules.account_limits({"a":2}), [{"account":"a","debit":1,"credit":0}], [{"account":"a","debit":2,"credit":0},{"account":"a","debit":1,"credit":0}])


def test_control_total():
    check(rules.control_total(2), [{"account":"a","debit":2,"credit":0},{"account":"b","debit":0,"credit":2}], [{"account":"a","debit":1,"credit":0},{"account":"b","debit":0,"credit":1}])
