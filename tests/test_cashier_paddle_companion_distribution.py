import importlib
from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/cashier-paddle/src"))
    return importlib.import_module("mss_pyweb_cashier_paddle")

def test_exports(pkg):assert len(pkg.__all__)==10 and all(hasattr(pkg,n) for n in pkg.__all__)
@pytest.mark.parametrize("name,module",[
    ("PaddleBilling","cashier_paddle"),("PaddleSubscriptions","paddle_subscriptions"),
    ("Payments","paddle_payments"),("SubscriptionItems","paddle_items"),
    ("Portal","paddle_portal"),("Transactions","paddle_transactions"),
])
def test_core_identity(pkg,name,module):assert getattr(pkg,name) is getattr(importlib.import_module("pyweb."+module),name)
def test_routes(pkg):
    db=object()
    app=FastAPI()
    app.include_router(pkg.billing_router(subscriptions=pkg.PaddleSubscriptions(db,b"a"),payments=pkg.Payments(db,b"b")))
    assert {"/billing/paddle/webhook","/billing/paddle/transaction-webhook"}<=set(app.openapi()["paths"])
def test_unsigned_requests(pkg):
    db=object();app=FastAPI()
    app.include_router(pkg.billing_router(subscriptions=pkg.PaddleSubscriptions(db,b"a"),payments=pkg.Payments(db,b"b")))
    client=TestClient(app)
    assert client.post("/billing/paddle/webhook",json={}).status_code==400
    assert client.post("/billing/paddle/transaction-webhook",json={}).status_code==400
def test_different_databases(pkg):
    with pytest.raises(ValueError):pkg.billing_router(subscriptions=pkg.PaddleSubscriptions(object(),b"a"),payments=pkg.Payments(object(),b"b"))
