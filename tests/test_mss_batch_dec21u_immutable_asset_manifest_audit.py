from pyweb import frontend_asset_cache_policy as m
import pytest
a='/assets/app-abcdefgh.js'
b='/assets/style-abcdefgh.css'
paths=[a,b]
scope={'type':'http','method':'GET','path':a,'headers':[]}
response={'type':'http.response.start','status':200,'headers':[]}

def test_asset_manifest_count():
    assert m.asset_manifest_count(paths)==2

def test_asset_manifest_names():
    assert m.asset_manifest_names(paths)==(a,b)

def test_asset_manifest_extensions():
    assert m.asset_manifest_extensions(paths)=={'.js':1,'.css':1}

def test_asset_manifest_digest():
    assert m.asset_manifest_digest(paths)==m.asset_manifest_digest(paths[::-1])

def test_asset_manifest_missing():
    assert m.asset_manifest_missing([a],paths)==(b,)

def test_asset_manifest_require():
    assert m.asset_manifest_require(paths,[a])==(a,b)

def test_asset_request_report():
    assert m.asset_request_report(scope,paths)=={'listed':True,'eligible':True}

def test_asset_response_report():
    assert m.asset_response_report(response)=={'eligible':True,'status':200}

def test_asset_cache_preview():
    assert m.asset_cache_preview(scope,response,paths)['headers']==[m.immutable_header()]

def test_asset_require_unchanged():
    assert m.asset_require_unchanged(paths,paths[::-1])
