import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_locale_catalog_endpoint import catalog_router
def client(catalogs,**kw):
    app=FastAPI()
    app.include_router(catalog_router(catalogs,**kw))
    return TestClient(app)
def test_unicode():assert client({"ps":{"hello":"سلام"}}).get("/frontend/locales/ps").json()=={"hello":"سلام"}
def test_region():assert client({"en-US":{}}).get("/frontend/locales/en-US").status_code==200
def test_missing():assert client({"en":{}}).get("/frontend/locales/ps").status_code==404
def test_cache():assert client({"en":{}},cache_seconds=0).get("/frontend/locales/en").headers["cache-control"]=="public, max-age=0"
def test_snapshot():
    catalogs={"en":{"hello":"before"}}
    c=client(catalogs)
    catalogs["en"]["hello"]="after"
    assert c.get("/frontend/locales/en").json()=={"hello":"before"}
@pytest.mark.parametrize("catalogs,opts",[({"en":{},"ps":{}},{"maximum":1}),({"en":{},"ps":{}},{"max_total_bytes":3}),({"en":{"x":"y"}},{"max_bytes":1}),({"en/x":{}},{}),({"en":{}},{"cache_seconds":True})])
def test_invalid(catalogs,opts):
    with pytest.raises(ValueError):catalog_router(catalogs,**opts)
