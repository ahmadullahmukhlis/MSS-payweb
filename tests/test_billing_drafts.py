from urllib.parse import parse_qs
import httpx,pytest
from pyweb.billing_drafts import DraftInvoices

def test_draft_lines_and_send_without_automatic_charge():
    calls=[];state={"id":"in_demo","customer":"cus_demo","currency":"usd","status":"draft","auto_advance":False,"collection_method":"send_invoice"}
    def handler(req):
        data=parse_qs(req.content.decode()) if req.content else {}
        calls.append((req.method,req.url.path,data))
        if req.method=="POST":assert req.headers["idempotency-key"]
        if req.url.path=="/v1/invoices" and req.method=="POST":
            assert data["auto_advance"]==["false"] and data["pending_invoice_items_behavior"]==["exclude"]
            return httpx.Response(200,json=state)
        if req.url.path=="/v1/prices/price_book":
            return httpx.Response(200,json={"id":"price_book","active":True,"type":"one_time","currency":"usd"})
        if req.url.path=="/v1/invoiceitems":
            item={"id":"ii_demo","customer":"cus_demo","invoice":"in_demo","currency":"usd","amount":500,"quantity":1}
            if req.method=="GET":return httpx.Response(200,json={"data":[item],"has_more":False})
            if "price" in data:item["price"]={"id":"price_book"}
            return httpx.Response(200,json=item)
        return httpx.Response(200,json=state)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        b=DraftInvoices("test",lambda p,c,a:p==1,success_url="https://example.org/ok",cancel_url="https://example.org/no",prices={"book":"price_book"},client=client)
        assert b.create_draft(1,"cus_demo",currency="usd",days_until_due=14,request_id="create")["status"]=="draft"
        assert b.add_price(1,"cus_demo","in_demo","book",request_id="price")["id"]=="ii_demo"
        assert b.add_amount(1,"cus_demo","in_demo",amount=500,currency="usd",description="Service",request_id="line")["amount"]==500
        assert len(b.items(1,"cus_demo","in_demo")["data"])==1
        with pytest.raises(PermissionError):b.add_price(2,"cus_demo","in_demo","book",request_id="denied")
        with pytest.raises(ValueError):b.send(1,"cus_demo","in_demo",request_id="send")
        state["status"]="open"
        with pytest.raises(ValueError):b.add_price(1,"cus_demo","in_demo","book",request_id="late")
        assert b.send(1,"cus_demo","in_demo",request_id="send")["status"]=="open"
        assert not any(path.endswith("/pay") for _,path,_ in calls)

def test_cross_customer_rejected_before_line_write():
    def handler(req):
        assert req.method=="GET"
        return httpx.Response(200,json={"id":"in_demo","customer":"cus_other","status":"draft","currency":"usd"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        b=DraftInvoices("test",lambda *a:True,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        with pytest.raises(PermissionError):b.add_amount(1,"cus_demo","in_demo",amount=500,currency="usd",description="Service",request_id="line")
