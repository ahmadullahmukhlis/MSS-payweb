import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse,Response
from fastapi.testclient import TestClient
from pyweb import frontend_asset_cache_policy as m
PATH="/assets/main-abcdefgh.js"

def test_heuristic_configured_lifetime():
    app=FastAPI();app.add_middleware(m.AssetCachePolicy,max_age=123)
    app.add_api_route(PATH,lambda:Response("ok",media_type="text/javascript"),methods=["GET","HEAD"])
    client=TestClient(app)
    assert client.get(PATH).headers["cache-control"]=="public, max-age=123, immutable"
    assert client.head(PATH).headers["cache-control"]=="public, max-age=123, immutable"

def test_query_and_private_request_do_not_get_public_cache():
    app=FastAPI();app.add_middleware(m.ManifestAssetCachePolicy,paths=[PATH])
    app.add_api_route(PATH,lambda:Response("ok"),methods=["GET"])
    c=TestClient(app)
    for url,headers in ((PATH+"?preview=1",{}),(PATH,{"Cache-Control":"no-store"}),(PATH,{"Proxy-Authorization":"test"})):
        assert "cache-control" not in c.get(url,headers=headers).headers

def test_html_and_download_responses_not_public():
    for headers in ([(b"content-type",b"text/html; charset=utf-8")],[(b"content-disposition",b"attachment")],[(b"content-type",b"text/event-stream")]):
        message={"type":"http.response.start","status":200,"headers":headers}
        assert m.rewrite_asset_start(message)==message

def test_manifest_requirement_supports_one_shot_generator():
    assert m.asset_manifest_require(iter([PATH]),iter([PATH]))==(PATH,)

def test_malformed_inventory_rejected():
    for paths in (None,b"abc",{"x":PATH}):
        with pytest.raises(ValueError):m.asset_allowlist(paths)
