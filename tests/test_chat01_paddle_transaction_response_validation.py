import pytest
from pyweb.paddle_transactions import Transactions
from pyweb.cashier_paddle import PaddleBilling

customer="ctm_"+"a"*26

def test_policy(monkeypatch):
    monkeypatch.setattr(PaddleBilling,"__init__",lambda *a,**k:pytest.fail("unexpected allocation"))
    with pytest.raises(TypeError):Transactions(authorize=None)

@pytest.mark.parametrize("row",[[],{"customer_id":customer,"details":[]},{"customer_id":customer,"details":{"totals":[]}}])
def test_row(row):
    with pytest.raises(ValueError):Transactions._summary(row,customer)

@pytest.mark.parametrize("payload",[[],{"meta":None},{"meta":{"pagination":[]}}])
def test_envelope(payload):
    class Response:
        def raise_for_status(self):pass
        def json(self):return payload
    class HTTP:
        def get(self,*a,**k):return Response()
    t=object.__new__(Transactions)
    t.authorize=lambda *a:True
    t.http=HTTP()
    with pytest.raises(ValueError):t.page("actor",customer)

def test_invoice_url():
    t=object.__new__(Transactions)
    t.authorize=lambda *a:True
    t.get=lambda *a:{"status":"completed"}
    t._call=lambda *a:{"url":"https://paddle-production-invoice-service-pdfs.s3.amazonaws.com/a\x7f"}
    with pytest.raises(ValueError):t.invoice("actor",customer,"txn_"+"a"*26)
