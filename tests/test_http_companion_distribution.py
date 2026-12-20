import importlib
from pathlib import Path
import pytest,httpx
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/http/src"))
    return importlib.import_module("mss_pyweb_http")
def response(body,media="application/json",status=200):return httpx.Response(status,content=body,headers={"content-type":media},request=httpx.Request("GET","https://example.org"))
def test_json(pkg):assert pkg.require_json(response(b'{"a":1}'))=={"a":1}
def test_suffix(pkg):assert pkg.require_json(response(b'{}',"application/problem+json"))=={}
def test_status(pkg):
    with pytest.raises(httpx.HTTPStatusError):pkg.require_json(response(b'{}',status=400))
def test_media(pkg):
    with pytest.raises(ValueError):pkg.require_json(response(b'{}',"text/plain"))
def test_size(pkg):
    with pytest.raises(ValueError):pkg.require_json(response(b'{}'),maximum=1)
def test_exact(pkg):assert pkg.require_json(response(b'{}'),maximum=2)=={}
@pytest.mark.parametrize("body",[b'{"x":1,"x":2}',b'NaN',b'1e999',b'not json'])
def test_invalid(pkg,body):
    with pytest.raises(ValueError):pkg.require_json(response(body))
