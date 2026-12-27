import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_spa_fallback_route import accepts_html, spa_router, strict_spa_router, validate_prefix


def client(factory=spa_router, **options):
    app=FastAPI()
    app.include_router(factory("<div id='app'>é</div>",**options))
    return TestClient(app)


def test_legacy_browser_and_wildcards():
    c=client()
    assert c.get('/app/settings').status_code==200
    assert c.get('/app/settings',headers={'Accept':'text/*'}).status_code==200
    assert c.get('/app/settings',headers={'Accept':'application/json'}).status_code==404


def test_reserved_paths_on_legacy_router():
    c=client()
    for path in ('/app/api','/app/api/users','/app/assets','/app/missing.js'):
        assert c.get(path).status_code==404
    assert c.get('/app/apiary').status_code==200
    assert client(reserved=('/internal',)).get('/app/internal/users').status_code==404


@pytest.mark.parametrize('header',['text/html;q=0, */*;q=1','text/html;q=0, text/html;q=1','text/html;q=1.01','text/html;q=1;q=0','text/html;q=nan','text/html;q=1e0','text/html;q=0.1234'])
def test_explicit_denials_and_invalid_quality(header):
    assert not accepts_html(header,allow_wildcards=True)
    assert not accepts_html(header)


def test_multiple_accept_fields_and_strict_compatibility():
    c=client()
    assert c.get('/app',headers=[('Accept','text/html;q=0'),('Accept','*/*')]).status_code==404
    strict=client(strict_spa_router)
    assert strict.get('/app',headers={'Accept':'text/html;q = 0.5'}).status_code==200
    assert strict.get('/app').status_code==404


def test_head_preserves_headers_without_body():
    c=client(private=True)
    get=c.get('/app');head=c.head('/app')
    assert head.status_code==get.status_code==200
    assert head.content==b''
    assert head.headers['content-length']==str(len(get.content))
    assert head.headers['cache-control']=='no-store'
    assert head.headers['vary']=='Accept'
    assert c.head('/app/api').status_code==404


def test_prefix_and_accept_budgets():
    with pytest.raises(ValueError):validate_prefix('/'+'x'*2048)
    assert not accepts_html(','.join(['application/json']*101),allow_wildcards=True)
