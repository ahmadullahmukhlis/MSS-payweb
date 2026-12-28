import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import frontend_locale_catalog_endpoint as m

def test_legacy_router_rejects_unsafe_catalogs():
    for values in ({"__proto__":"x"},{"":"x"},{"a":"\ud800"}):
        with pytest.raises(ValueError):m.catalog_router({"en":values})
        with pytest.raises(ValueError):m.validate_catalog(values)

def test_budget_matches_transmitted_body_and_head():
    app=FastAPI()
    app.include_router(m.catalog_router({"ps":{"x":"سلام"}},max_bytes=16))
    c=TestClient(app)
    r=c.get("/frontend/locales/ps")
    h=c.head("/frontend/locales/ps")
    assert r.status_code==h.status_code==200 and h.content==b""
    assert int(h.headers["content-length"])==len(r.content)
    assert r.headers["content-language"]=="ps"
    assert c.get("/frontend/locales/unknown").headers["cache-control"]=="no-store"

def test_translation_budget_checked_before_repeated_expansion():
    with pytest.raises(ValueError):m.render_translation({"x":"{p}"*4},"x",{"p":"a"*100000})

def test_invalid_translation_parameters():
    for value in (float("inf"),float("nan"),2**5000,"\ud800"):
        with pytest.raises(ValueError):m.render_translation({"x":"{p}"},"x",{"p":value})

def test_formatting_and_coverage():
    assert m.render_translation({"x":"{{x}} {name}!"},"x",{"name":"سلام"})=="{x} سلام!"
    assert m.catalog_coverage_report({"en":{"a":"a","b":"b"},"ps":{"a":"a"}},"en")["ps"]["missing"]==("b",)
