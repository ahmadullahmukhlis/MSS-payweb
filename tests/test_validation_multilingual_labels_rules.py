import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_multilingual_labels_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_normalized_unique():
    check(rules.normalized_unique(), ["کور","کتاب"], ["É","é"])


def test_display_budget():
    check(rules.display_budget(6), ["کور"], ["کور","کتاب"])


def test_single_direction():
    check(rules.single_direction(), ["کور","Home"], ["کورHome"])


def test_no_leading_marks():
    check(rules.no_leading_marks(), ["کتاب"], ["́a"])


def test_digit_consistency():
    check(rules.digit_consistency(), ["۱۲۳","123"], ["۱2۳"])
