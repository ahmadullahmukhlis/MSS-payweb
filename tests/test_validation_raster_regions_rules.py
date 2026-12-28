import pytest
from fastapi import HTTPException

from pyweb.form_request import FormRequest
from pyweb import validation_raster_regions_rules as rules


def check(rule, valid, invalid):
    form = FormRequest({"value": ["required", rule]}, authorize=lambda *_: True)
    assert form.validate({"value": valid}) == {"value": valid}
    for bad in (invalid, {"unexpected": []}):
        with pytest.raises(HTTPException) as failure:
            form.validate_http({"value": bad})
        assert failure.value.status_code == 422
        assert failure.value.detail["errors"]["value"] == [rule.message]




def test_inside_canvas():
    check(rules.inside_canvas(3, 3), [[1,1,2,2]], [[2,1,2,2]])


def test_non_overlapping():
    check(rules.non_overlapping(), [[0,0,2,2],[2,0,1,1]], [[0,0,2,2],[1,0,1,1]])


def test_aspect_ratio():
    check(rules.aspect_ratio(4, 3), [[0,0,8,6]], [[0,0,8,7]])


def test_pixel_budget():
    check(rules.pixel_budget(5), [[0,0,2,2]], [[0,0,2,3]])


def test_tile_alignment():
    check(rules.tile_alignment(2), [[0,0,4,4]], [[0,1,4,4]])
