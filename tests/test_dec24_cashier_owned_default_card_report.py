import httpx
import pytest
from pyweb.billing_saved_cards import SavedCards,default_card_report
from pyweb.billing_advanced import BillingError

@pytest.fixture
def provider():
    state={"account":{"id":"cus_demo","invoice_settings":{"default_payment_method":"pm_demo"}},
           "card":{"id":"pm_demo","customer":"cus_demo","type":"card","card":{
               "brand":"visa","last4":"4242","exp_month":1,"exp_year":2030,"fingerprint":"private"}},
           "calls":[]}
    def handler(req):
        state["calls"].append((req.method,req.url.path))
        return httpx.Response(200,json=state["account"] if "/customers/" in req.url.path else state["card"])
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        yield SavedCards("test",lambda p,c,a:p==1,success_url="https://example.org/ok",
                         cancel_url="https://example.org/no",client=client),state

def test_default_card_report(provider):
    service,state=provider
    report=default_card_report(service,1,"cus_demo",year=2029,month=12)
    assert report["status"]=="expiring" and report["configured"]
    assert set(report["card"])=={"id","brand","exp_month","exp_year","status"}
    assert state["calls"]==[("GET","/v1/customers/cus_demo"),("GET","/v1/payment_methods/pm_demo")]

def test_missing_default(provider):
    service,state=provider
    state["account"]["invoice_settings"]["default_payment_method"]=None
    assert default_card_report(service,1,"cus_demo",year=2030,month=1)=={
        "configured":False,"card":None,"status":"missing"}
    assert len(state["calls"])==1

def test_foreign_card_denied(provider):
    service,state=provider
    state["card"]["customer"]="cus_other"
    with pytest.raises(PermissionError):service.default_card(1,"cus_demo")

def test_denial_and_invalid_options_precede_network(provider):
    service,state=provider
    with pytest.raises(PermissionError):service.default_card(2,"cus_demo")
    with pytest.raises(ValueError):default_card_report(service,1,"cus_demo",year=2030,month=13)
    assert not state["calls"]

def test_malformed_default(provider):
    service,state=provider
    state["account"]["invoice_settings"]={}
    with pytest.raises(BillingError):service.default_card(1,"cus_demo")
