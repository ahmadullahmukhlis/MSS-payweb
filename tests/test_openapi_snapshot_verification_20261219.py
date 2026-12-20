import pytest
from pyweb import frontend_api_contract_snapshot as m
from fastapi import FastAPI
def app():
    a=FastAPI()
    @a.get("/items")
    def items():return []
    return a

def test_select_paths():
    with pytest.raises(ValueError):m.select_paths(["/a","/a"])

def test_encode_snapshot():
    assert len(m.encode_snapshot({"openapi":"3.1.0","paths":{},"components":{}})["sha256"])==64

def test_verify_snapshot():
    s=m.contract_snapshot(app(),paths=["/items"]);assert "/items" in m.verify_snapshot(s)["paths"]

def test_checked_snapshot():
    with pytest.raises(ValueError):m.checked_snapshot(app(),["/items"],max_bytes=1)

def test_operation_keys():
    assert m.operation_keys(m.checked_snapshot(app(),["/items"]))==(("GET","/items"),)

def test_method_snapshot():
    assert m.operation_keys(m.method_snapshot(m.checked_snapshot(app(),["/items"]),["POST"]))==()

def test_snapshot_changes():
    s=m.checked_snapshot(app(),["/items"]);assert m.snapshot_changes(s,s)["changed"]==()

def test_require_digest():
    s=m.checked_snapshot(app(),["/items"])
    with pytest.raises(ValueError):m.require_digest(s,"0"*64)

def test_snapshot_report():
    assert m.snapshot_report(m.checked_snapshot(app(),["/items"]))["operations"]==1

def test_require_operations():
    s=m.checked_snapshot(app(),["/items"]);assert m.require_operations(s,[("GET","/items")]) is s
