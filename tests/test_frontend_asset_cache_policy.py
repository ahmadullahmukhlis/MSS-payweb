from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_asset_cache_policy import AssetCachePolicy
def test_policy():
    app=FastAPI()
    app.add_middleware(AssetCachePolicy)
    @app.get("/assets/main-abcdefgh.js")
    def asset():return "synthetic asset"
    c=TestClient(app)
    assert "immutable" in c.get("/assets/main-abcdefgh.js").headers["cache-control"]
    assert "cache-control" not in c.get("/assets/missing-abcdefgh.js").headers
