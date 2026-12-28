import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_range_sets_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_disjoint():
    check(rules.disjoint(), [[4,6],[1,4]], [[1,4],[3,6]])


def test_exact_partition():
    check(rules.exact_partition(1, 6), [[1,3],[3,6]], [[1,3],[4,6]])


def test_peak_concurrency():
    check(rules.peak_concurrency(2), [[1,3],[2,5]], [[1,4],[2,5],[3,6]])


def test_union_budget():
    check(rules.union_budget(4), [[1,4],[2,5]], [[1,4],[3,6]])


def test_required_coverage():
    check(rules.required_coverage(2, 6), [[1,4],[3,7]], [[1,3],[4,7]])
