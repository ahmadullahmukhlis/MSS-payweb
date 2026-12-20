import pytest
from pyweb import billing_sandbox_contract as m
from types import SimpleNamespace
def fixture(customer="cus_a"):return {"customer":customer,"payment":"pi_a","setup":"seti_a"}
def contract():
    return SimpleNamespace(check=lambda *a:{"customer":True,"payment_intent":True,"setup_intent":True})

def test_validate_fixture():
    assert m.validate_fixture(fixture())==fixture()

def test_validate_fixtures():
    with pytest.raises(ValueError):m.validate_fixtures([fixture(),fixture()])

def test_validate_check_result():
    with pytest.raises(ValueError):m.validate_check_result({"customer":1})

def test_check_fixture():
    assert m.check_fixture(contract(),fixture())["customer"]

def test_fixture_result():
    assert m.fixture_result({"customer":True,"payment_intent":False,"setup_intent":True})["failed"]==("payment_intent",)

def test_run_fixtures():
    assert m.run_fixtures(contract(),[fixture()])[0]["passed"]

def test_suite_report():
    assert m.suite_report([{"index":0,"passed":False}])["failed_indices"]==(0,)

def test_require_suite():
    with pytest.raises(m.BillingError):m.require_suite([])

def test_sandbox_suite():
    with pytest.raises(ValueError):m.sandbox_suite("sk_live_invalid",[fixture()])

def test_fixture_inventory():
    assert m.fixture_inventory([fixture()])["customers"]==1
