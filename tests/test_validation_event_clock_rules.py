import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_event_clock_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_distinct_instants():
    check(rules.distinct_instants(), ["2024-01-01T00:00Z"], ["2024-01-01T00:00Z","2024-01-01T04:30+04:30"])


def test_clock_skew():
    check(rules.clock_skew(60), ["2024-01-01T00:01Z","2024-01-01T00:00Z"], ["2024-01-01T00:02Z","2024-01-01T00:00Z"])


def test_one_utc_day():
    check(rules.one_utc_day(), ["2024-01-01T12:00Z","2024-01-02T01:00+02:00"], ["2024-01-01T12:00Z","2024-01-02T01:00Z"])


def test_aligned_seconds():
    check(rules.aligned_seconds(900), ["2024-01-01T00:15Z"], ["2024-01-01T00:14Z"])


def test_rolling_limit():
    check(rules.rolling_limit(1, 120), ["2024-01-01T00:00Z","2024-01-01T00:02Z"], ["2024-01-01T00:00Z","2024-01-01T00:01Z"])
