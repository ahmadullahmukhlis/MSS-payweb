import httpx,pytest,shutil,subprocess
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.billing_payment_intents import IntentBilling
from pyweb.billing_confirmation import confirmation_router

def test_session_scope_no_secret_in_html_and_status_endpoint():
    row={"id":"pi_demo","customer":"cus_demo","status":"requires_action","amount":500,"currency":"usd",
         "client_secret":"pi_demo_secret_test","payment_method_types":["card"],"confirmation_method":"automatic",
         "next_action":{"type":"use_stripe_sdk"}}
    class Guards:
        def require(self,name):
            assert name=="web"
            def current(x_user:int|None=Header(default=None)):
                if x_user is None:raise HTTPException(401)
                return {"id":x_user}
            return current
    auth=type("Auth",(),{"guards":Guards()})()
    limiter=type("Limiter",(),{"allow":lambda self,key:True})()
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=row))) as provider:
        service=IntentBilling("sk_test_example",lambda *args:True,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=provider)
        app=FastAPI()
        app.include_router(confirmation_router(auth,service,publishable_key="pk_test_example123",
            customer_for=lambda user:"cus_demo",authorize_intent=lambda u,k,i:u["id"]==1,limiter=limiter))
        with TestClient(app) as client:
            path="/billing/confirm/payment/pi_demo"
            assert client.get(path).status_code==401
            assert client.get(path,headers={"X-User":"2"}).status_code==404
            page=client.get(path,headers={"X-User":"1"})
            assert page.status_code==200 and "pi_demo_secret_test" not in page.text
            assert page.headers["cache-control"]=="no-store"
            assert client.get(path+"/state",headers={"X-User":"1","Sec-Fetch-Site":"cross-site"}).status_code==403
            assert client.get(path+"/state",headers={"X-User":"1"}).json()["client_secret"]=="pi_demo_secret_test"
            row["status"]="succeeded"
            assert "client_secret" not in client.get(path+"/state",headers={"X-User":"1"}).json()
            row["status"]="requires_action";row["payment_method_types"]=["card","ideal"]
            assert client.get(path+"/state",headers={"X-User":"1"}).status_code==409

def test_browser_authentication_uses_server_status(tmp_path):
    node=shutil.which("node")
    if not node:pytest.skip("Node required")
    from importlib.resources import files
    path=tmp_path/"confirm.mjs"
    path.write_text(files("pyweb").joinpath("templates","billing_confirmation","confirm.mjs.tmpl").read_text())
    test=tmp_path/"test.mjs"
    test.write_text("""import assert from 'node:assert/strict';
import {authenticateExisting} from './confirm.mjs';
let reads=0,calls=0;
const status=await authenticateExisting('payment',{confirmCardPayment:async secret=>{
assert.equal(secret,'test-secret');calls++;return {paymentIntent:{status:'succeeded'}};
}},async()=>++reads===1?{status:'requires_action',client_secret:'test-secret'}:{status:'processing'});
assert.equal(status,'processing');assert.equal(calls,1);assert.equal(reads,2);
assert.equal(await authenticateExisting('setup',{},async()=>({status:'succeeded'})),'succeeded');
""")
    subprocess.run([node,str(test)],check=True,timeout=15)
