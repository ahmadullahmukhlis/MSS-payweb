import hashlib
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_locale_catalog_endpoint import versioned_catalog_router,catalog_digest

def test_catalog_conditional_delivery():
    app=FastAPI()
    app.include_router(versioned_catalog_router({"en":{"z":"Bye","a":"Hello"},"ps":{"a":"سلام"}},default="en",cache_seconds=120))
    c=TestClient(app);url="/frontend/locales/ps"
    response=c.get(url);tag=response.headers["etag"]
    assert response.json()=={"a":"سلام","z":"Bye"}
    assert tag=='"'+hashlib.sha256(response.content).hexdigest()+'"'
    assert tag=='"'+catalog_digest(response.json())+'"'
    assert response.headers["content-language"]=="ps"
    assert response.headers["cache-control"]=="public, max-age=120"
    head=c.head(url)
    assert head.content==b"" and head.headers["content-length"]==str(len(response.content))
    for condition in (tag,"W/"+tag,'"other", '+tag,"*"):
        result=c.get(url,headers={"If-None-Match":condition})
        assert result.status_code==304 and result.content==b"" and result.headers["etag"]==tag
    assert c.get(url,headers={"If-Match":'"other"'}).status_code==412
    assert c.get(url,headers={"If-None-Match":"bad"}).status_code==400
    assert c.get(url,headers=[("If-None-Match",tag),("If-None-Match",tag)]).status_code==400
    assert c.get("/frontend/locales/xx").headers["cache-control"]=="no-store"

def test_delivery_budget():
    with pytest.raises(ValueError):
        versioned_catalog_router({"en":{"x":"hello"},"ps":{}},default="en",max_total_bytes=10)
    with pytest.raises(ValueError):
        versioned_catalog_router({"en":{}},default="en",cache_seconds=True)
