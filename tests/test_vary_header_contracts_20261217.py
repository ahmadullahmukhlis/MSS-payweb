import pytest
from pyweb import http_response_vary_policy as m
from starlette.responses import Response

def test_validate_field():
    assert m.validate_field("Accept-Language")=="accept-language"

def test_parse_vary():
    assert m.parse_vary("Accept, accept")==("accept",)

def test_vary_fields():
    assert m.vary_fields(Response(headers={"Vary":"Accept"}))==("accept",)

def test_set_vary():
    assert m.set_vary(Response(),"Accept").headers["vary"]=="accept"

def test_merge_vary():
    r=Response(headers={"Vary":"Accept"});assert m.merge_vary(r,"Origin").headers["vary"]=="accept, origin"

def test_remove_vary():
    r=Response(headers={"Vary":"Accept, Origin"});assert m.remove_vary(r,"Origin").headers["vary"]=="accept"

def test_varies_on():
    assert m.varies_on(Response(headers={"Vary":"*"}),"Accept")

def test_vary_all():
    assert m.vary_all(Response()).headers["vary"]=="*"

def test_vary_dimensions():
    from starlette.datastructures import Headers
    assert m.vary_dimensions(Response(headers={"Vary":"Accept"}),Headers({"accept":"text/html"}))==(("accept",("text/html",)),)

def test_variant_matches():
    from starlette.datastructures import Headers
    assert not m.variant_matches(Response(headers={"Vary":"Accept"}),Headers({"accept":"a"}),Headers({"accept":"b"}))
