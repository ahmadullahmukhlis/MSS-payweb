import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_billing_dates_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_month_end_series():
    check(rules.month_end_series(), ["2024-02-29"], ["2024-02-28"])


def test_monthly_cadence():
    check(rules.monthly_cadence(), ["2024-12-31","2025-01-31"], ["2024-12-31","2025-02-28"])


def test_clamped_anchor():
    check(rules.clamped_anchor(30), ["2024-01-30","2024-02-29"], ["2024-02-28"])


def test_one_per_quarter():
    check(rules.one_per_quarter(), ["2024-03-01","2024-04-01"], ["2024-03-01","2024-02-01"])


def test_same_fiscal_year():
    check(rules.same_fiscal_year(4), ["2024-04-01","2025-03-31"], ["2024-03-31","2024-04-01"])
