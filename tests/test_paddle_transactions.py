import httpx,pytest
from pyweb.paddle_transactions import Transactions
def test_scoped_transaction_history_and_invoice():
    c="ctm_"+"a"*26;t="txn_"+"b"*26
    row={"id":t,"customer_id":c,"status":"completed","currency_code":"USD","details":{"totals":{"total":"500"}}}
    def provider(req):
        if req.url.path.endswith("/invoice"):return httpx.Response(200,json={"data":{"url":"https://paddle-production-invoice-service-pdfs.s3.amazonaws.com/invoices/a.pdf"}})
        if req.url.path=="/transactions":return httpx.Response(200,json={"data":[row],"meta":{"pagination":{"has_more":False}}})
        return httpx.Response(200,json={"data":row})
    with httpx.Client(transport=httpx.MockTransport(provider)) as client:
        s=Transactions("secret",{"pro":"pri_"+"c"*26},authorize=lambda *a:True,client=client)
        assert s.page(1,c)["data"][0]["total_minor"]=="500"
        assert s.invoice(1,c,t).endswith(".pdf")
        with pytest.raises(PermissionError):s.get(1,"ctm_"+"z"*26,t)
