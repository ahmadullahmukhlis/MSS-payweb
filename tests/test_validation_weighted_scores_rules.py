import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_weighted_scores_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]


def test_weight_total():
    check(rules.weight_total(100), [[1,60],[3,40]], [[1,60],[3,30]])


def test_weighted_floor():
    check(rules.weighted_floor(3), [[2,1],[4,1]], [[2,2],[4,1]])


def test_influence_limit():
    check(rules.influence_limit(60), [[1,3],[2,2]], [[1,4],[2,1]])


def test_passing_weight():
    check(rules.passing_weight(3, 2), [[2,1],[4,3]], [[2,3],[4,1]])


def test_weighted_variance():
    check(rules.weighted_variance(1), [[2,1],[4,1]], [[1,1],[5,1]])
