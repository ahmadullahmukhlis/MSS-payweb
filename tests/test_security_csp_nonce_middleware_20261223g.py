import pytest
import asyncio
from pyweb import security_csp_nonce_middleware as m
POLICY={"default-src":["'self'"],"object-src":["'none'"],"frame-ancestors":["'none'"],"script-src":["'self'"]}

def test_nonce_policy():
    with pytest.raises(ValueError):m.nonce_policy({**POLICY,'script-src':["'unsafe-inline'"]})

def test_current_nonce():
    with pytest.raises(RuntimeError):m.current_nonce()

def test_nonce_scope():
    with m.nonce_scope() as outer:
        with m.nonce_scope() as inner:assert inner!=outer and m.current_nonce()==inner
        assert m.current_nonce()==outer

def test_nonce_header():
    assert "'nonce-" in m.nonce_header(POLICY,'a'*32)

def test_nonce_template_context():
    with m.nonce_scope() as n:assert m.nonce_template_context({'x':1})=={'x':1,'csp_nonce':n}

def test_nonce_dependency():
    with m.nonce_scope() as n:assert m.nonce_dependency()==n

def test_html_response_headers():
    r=m.html_response_headers([(b'content-type',b'text/html'),(b'etag',b'x')],'default-src none');assert (b'cache-control',b'no-store') in r and (b'etag',b'x') not in r

def test_nonce_middleware():
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse
    from fastapi.testclient import TestClient
    app=FastAPI()
    @app.get('/')
    async def page():return HTMLResponse(m.current_nonce())
    with TestClient(m.nonce_middleware(app,directives=POLICY)) as c:
        a,b=c.get('/'),c.get('/');assert a.text!=b.text and ('nonce-'+a.text) in a.headers['content-security-policy'] and a.headers['cache-control']=='no-store'

def test_install_nonce_middleware():
    from fastapi import FastAPI
    assert m.install_nonce_middleware(FastAPI(),directives=POLICY).user_middleware

def test_render_nonce_template():
    with m.nonce_scope() as n:assert m.render_nonce_template(lambda t,c:c['csp_nonce'],'home')==n
