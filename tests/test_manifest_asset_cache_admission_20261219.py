import pytest
from pyweb import frontend_asset_cache_policy as m
import asyncio
def scope(path="/assets/app-abcdef12.js",headers=()):
    return {"type":"http","path":path,"method":"GET","headers":list(headers)}

def test_validate_asset_prefix():
    with pytest.raises(ValueError):m.validate_asset_prefix("/")

def test_validate_asset_path():
    assert m.validate_asset_path("/assets/app-abcdef12.js")=="/assets/app-abcdef12.js"

def test_asset_allowlist():
    assert len(m.asset_allowlist(["/assets/app-abcdef12.js"]*2))==1

def test_request_eligible():
    assert not m.request_eligible(scope(headers=[(b"cookie",b"x=y")]),{"/assets/app-abcdef12.js"})

def test_response_eligible():
    assert not m.response_eligible({"type":"http.response.start","status":200,"headers":[(b"vary",b"Cookie")]})

def test_immutable_header():
    assert m.immutable_header(60)[1]==b"public, max-age=60, immutable"

def test_rewrite_asset_start():
    assert m.rewrite_asset_start({"type":"http.response.start","status":200,"headers":[]})["headers"]==[m.immutable_header()]

def test_ManifestAssetCachePolicy():
    seen=[]
    async def app(scope,receive,send):await send({"type":"http.response.start","status":200,"headers":[]})
    async def send(message):seen.append(message)
    asyncio.run(m.ManifestAssetCachePolicy(app,paths=["/assets/app-abcdef12.js"])(scope(),None,send))
    assert m.immutable_header() in seen[0]["headers"]

def test_install_manifest_cache():
    from fastapi import FastAPI
    a=FastAPI();assert m.install_manifest_cache(a,paths=["/assets/app-abcdef12.js"]) is a

def test_asset_changes():
    assert m.asset_changes(["/assets/app-abcdef12.js"],["/assets/app-abcdef34.js"])["added"]==("/assets/app-abcdef34.js",)
