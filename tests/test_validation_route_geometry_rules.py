import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_route_geometry_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_service_radius():
    check(rules.service_radius((0,0), 120), [[0,1]], [[0,2]])


def test_leg_limit():
    check(rules.leg_limit(250), [[0,179],[0,-179]], [[0,179],[0,-175]])


def test_route_length():
    check(rules.route_length(200, 250), [[0,0],[0,1],[0,2]], [[0,0],[0,1]])


def test_return_trip():
    check(rules.return_trip(1), [[0,0],[0,1],[0,0]], [[0,0],[0,1],[1,0]])


def test_minimum_separation():
    check(rules.minimum_separation(1), [[0,0],[0,1]], [[0,0],[0,0]])
