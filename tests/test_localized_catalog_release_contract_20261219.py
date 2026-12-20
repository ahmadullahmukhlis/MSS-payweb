import pytest
from pyweb import frontend_locale_catalog_endpoint as m
from fastapi import FastAPI
from fastapi.testclient import TestClient
def catalogs():return {"en":{"hello":"Hello"},"ps":{"hello":"سلام"}}

def test_validate_locale():
    with pytest.raises(ValueError):m.validate_locale("../en")

def test_validate_catalog():
    with pytest.raises(ValueError):m.validate_catalog({"__proto__":"x"})

def test_catalog_inventory():
    assert set(m.catalog_inventory(catalogs()))=={"en","ps"}

def test_catalog_gaps():
    assert m.catalog_gaps({"en":{"a":"a"},"ps":{}},"en")["ps"]["missing"]==("a",)

def test_require_catalog_parity():
    with pytest.raises(ValueError):m.require_catalog_parity({"en":{"a":"a"},"ps":{}},"en")

def test_resolve_catalog():
    assert m.resolve_catalog({"en":{"a":"a"},"ps":{}},"ps",default="en")=={"a":"a"}

def test_catalog_digest():
    assert len(m.catalog_digest({"hello":"سلام"}))==64

def test_catalog_changes():
    assert m.catalog_changes({"a":"x"},{"a":"y"})["changed"]==("a",)

def test_versioned_catalog_router():
    a=FastAPI();a.include_router(m.versioned_catalog_router(catalogs(),default="en"));c=TestClient(a);r=c.get("/frontend/locales/ps");assert r.json()=={"hello":"سلام"} and c.get("/frontend/locales/ps",headers={"If-None-Match":r.headers["etag"]}).status_code==304

def test_release_report():
    assert m.release_report(catalogs(),"en")["locales"]==("en","ps")
