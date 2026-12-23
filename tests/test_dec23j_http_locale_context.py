import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_locale_context import *
def test_policy():
    assert locale_policy(["en","ps"],default="en")==(("en","ps"),"en")
def test_current():
    assert current_locale("en")=="en"
def test_require():
    with pytest.raises(RuntimeError):require_locale()
def test_bind():
    with bind_locale("ps"):
        assert require_locale()=="ps"
        with bind_locale("fa"):assert current_locale()=="fa"
        assert current_locale()=="ps"
    assert current_locale() is None
def test_header():
    assert locale_header({"headers":[(b"accept-language",b"ps")]})=="ps"
def test_select():
    assert locale_select({"headers":[(b"accept-language",b"fa")]},["en","ps"],default="en",strict=True) is None
def test_headers():
    assert (b"vary",b"Accept-Language") in locale_response_headers([],"ps")
    assert (b"content-language",b"fa") in locale_response_headers([(b"content-language",b"fa")],"ps")
def test_rejection():
    assert locale_rejection(406).status_code==406
def test_middleware():
    app=FastAPI()
    @app.get("/")
    async def home():return {"locale":require_locale()}
    c=TestClient(LocaleMiddleware(app,languages=["en","ps"],default="en",strict=True))
    r=c.get("/",headers={"Accept-Language":"ps"})
    assert r.json()=={"locale":"ps"} and r.headers["Content-Language"]=="ps"
    assert c.get("/",headers={"Accept-Language":"fa"}).status_code==406
    assert current_locale() is None
def test_install():
    app=FastAPI();assert install_locale_middleware(app,languages=["en"],default="en") is app
