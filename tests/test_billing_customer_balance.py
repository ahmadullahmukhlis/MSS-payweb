from urllib.parse import parse_qs
import httpx,pytest
from pyweb.billing_customer_balance import CustomerBalances
from pyweb.billing_advanced import BillingError

def test_credit_debit_permissions_and_ledger():
    writes=[]; balance=[0]
    def handler(req):
        if req.url.path=="/v1/customers/cus_demo":
            return httpx.Response(200,json={"id":"cus_demo","balance":balance[0],"currency":"usd"})
        if req.method=="POST":
            data=parse_qs(req.content.decode())
            amount=int(data["amount"][0]);balance[0]+=amount
            row={"id":f"cbtxn_{len(writes)+1}","customer":"cus_demo","currency":"usd","type":"adjustment","amount":amount,"ending_balance":balance[0]}
            writes.append((req.headers["idempotency-key"],row))
            return httpx.Response(200,json=row)
        return httpx.Response(200,json={"data":[row for _,row in writes],"has_more":False})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        b=CustomerBalances("test",lambda p,c,a:p=="operator" or a=="balance:read",success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        assert b.credit("operator","cus_demo",500,currency="usd",description="Adjustment",request_id="one")["amount"]==-500
        assert b.debit("operator","cus_demo",200,currency="usd",description="Correction",request_id="two")["ending_balance"]==-300
        assert b.balance("reader","cus_demo")["amount"]==-300
        assert len(b.transactions("operator","cus_demo")["data"])==2
        with pytest.raises(PermissionError):b.credit("reader","cus_demo",500,currency="usd",description="Adjustment",request_id="three")
        with pytest.raises(ValueError):b.debit("operator","cus_demo",True,currency="usd",description="bad",request_id="four")
        assert len(writes)==2 and writes[0][0]!=writes[1][0]

def test_reject_mismatched_provider_adjustment():
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json={"id":"cbtxn_x","customer":"cus_other"}))) as client:
        b=CustomerBalances("test",lambda *a:True,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        with pytest.raises(BillingError):b.credit(1,"cus_demo",100,currency="usd",description="Credit",request_id="x")
