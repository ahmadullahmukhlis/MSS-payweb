import pytest,json
from pyweb.frontend_api_contract_snapshot import contract_snapshot
class App:
    def openapi(self):return {"openapi":"3.1.0","paths":{"/a":{},"/b":{}},"components":{"schemas":{}}}
def snap(paths=("/a",),**kw):return contract_snapshot(App(),paths=paths,**kw)
def test_selected():assert list(json.loads(snap()["json"])["paths"])==["/a"]
def test_order():assert snap(["/a","/b"])==snap(["/b","/a"])
def test_generator():assert snap(iter(["/a"]))==snap()
def test_match():assert snap(expected_sha256=snap()["sha256"])==snap()
def test_mismatch():
    with pytest.raises(ValueError):snap(expected_sha256="0"*64)
def test_exact_budget():assert snap(max_bytes=len(snap()["json"]))==snap()
def test_byte_budget():
    with pytest.raises(ValueError):snap(max_bytes=1)
def test_path_budget():
    with pytest.raises(ValueError):snap(["/a","/b"],max_paths=1)
def test_scalar_paths():
    with pytest.raises(ValueError):snap("/a")
def test_invalid_digest():
    with pytest.raises(ValueError):snap(expected_sha256="invalid")
