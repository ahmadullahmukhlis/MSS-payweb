import os
import httpx,pytest
from pyweb.billing_sandbox_contract import SandboxContract
from pyweb.billing_advanced import BillingError

def test_read_only_contract_and_mode_guard():
    calls=[]
    def handler(req):
        calls.append(req)
        assert req.method=="GET"
        if req.url.path.endswith("/cus_demo"):
            row={"id":"cus_demo","livemode":False}
        elif req.url.path.endswith("/pi_demo"):
            row={"id":"pi_demo","customer":"cus_demo","status":"succeeded","amount":500,"currency":"usd","livemode":False}
        else:
            row={"id":"seti_demo","customer":"cus_demo","status":"succeeded","livemode":False}
        return httpx.Response(200,json=row)
    with httpx.Client(transport=httpx.MockTransport(handler)) as provider:
        with pytest.raises(ValueError):SandboxContract("sk_live_example123",client=provider)
        service=SandboxContract("sk_test_example123",client=provider)
        with pytest.raises(ValueError):service.check("cus_demo","pi_demo","wrong")
        assert not calls
        assert service.check("cus_demo","pi_demo","seti_demo")=={"customer":True,"payment_intent":True,"setup_intent":True}
        assert len(calls)==3

def test_live_testmode_read_only_contract():
    if os.environ.get("PYWEB_STRIPE_SANDBOX_CHECK")!="1":
        pytest.skip("Explicit sandbox check not enabled")
    names=("PYWEB_STRIPE_TEST_SECRET","PYWEB_STRIPE_TEST_CUSTOMER","PYWEB_STRIPE_TEST_PAYMENT","PYWEB_STRIPE_TEST_SETUP")
    values=[os.environ.get(name) for name in names]
    if not all(values):pytest.fail("Required Stripe test fixtures are missing",pytrace=False)
    service=None
    try:
        service=SandboxContract(values[0])
        result=service.check(*values[1:])
    except (ValueError,PermissionError,BillingError):
        pytest.fail("Stripe test-mode read-only contract failed; check fixture ownership, key permissions and API version",pytrace=False)
    finally:
        if service:service.close()
    assert all(result.values())
