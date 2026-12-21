import pytest
from pyweb.billing_provider_price_catalog import *
E={"basic":{"currency":"usd","amount_minor":100,"interval":"month"}}
class C:
    def plan_selection(self,plans):return tuple(plans)
    def inspect_many(self,plans):return tuple({"plan":p,**E[p]} for p in plans)
def test_expect():
    with pytest.raises(ValueError):catalog_expectations(C(),{"basic":{}})
def test_snapshot():assert catalog_snapshot(C(),["basic"])==E
def test_compare():assert catalog_compare(E,{})["missing"]==("basic",)
def test_gate():assert catalog_gate(C(),E)["ready"]
def test_require():assert catalog_require(C(),E)["prices"]==E
def test_digest():assert len(catalog_digest(E))==64
def test_require_digest():
    with pytest.raises(RuntimeError):catalog_require_digest(C(),["basic"],"0"*64)
def test_authorized():
    with pytest.raises(PermissionError):catalog_authorized_gate(C(),E,actor=1,authorize=lambda *_:False)
def test_release():assert catalog_release_check(C(),E,lambda r:r["ready"])
def test_public():assert catalog_public_prices(C(),E)[0]["plan"]=="basic"
