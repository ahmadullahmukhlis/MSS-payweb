import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/testing/src"))
    return importlib.import_module("mss_pyweb_testing")
def test_response(pkg):
    with pkg.contract_client([pkg.ExpectedRequest("GET","/x",response_json={"ok":True})]) as c:
        assert c.get("/x").json()=={"ok":True}
def test_missing(pkg):
    with pytest.raises(AssertionError):
        with pkg.contract_client([pkg.ExpectedRequest("GET","/x")]):pass
def test_unexpected(pkg):
    with pytest.raises(AssertionError):
        with pkg.contract_client([]) as c:c.get("/x")
def test_order(pkg):
    with pytest.raises(AssertionError):
        with pkg.contract_client([pkg.ExpectedRequest("GET","/a")]) as c:c.get("/b")
def test_method(pkg):
    with pytest.raises(AssertionError):
        with pkg.contract_client([pkg.ExpectedRequest("GET","/x")]) as c:c.post("/x")
def test_json(pkg):
    with pkg.contract_client([pkg.ExpectedRequest("POST","/x",request_json={"a":1},match_json=True)]) as c:c.post("/x",json={"a":1})
def test_close(pkg):
    with pkg.contract_client([]) as c:pass
    assert c.is_closed
def test_original_exception(pkg):
    with pytest.raises(RuntimeError,match="original"):
        with pkg.contract_client([pkg.ExpectedRequest("GET","/x")]):raise RuntimeError("original")
def test_status(pkg):
    with pkg.contract_client([pkg.ExpectedRequest("GET","/x",response_status=503)]) as c:assert c.get("/x").status_code==503
def test_empty(pkg):
    with pkg.contract_client([]):pass
