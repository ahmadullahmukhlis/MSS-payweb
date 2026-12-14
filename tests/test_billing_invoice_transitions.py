import httpx
import pytest
from pyweb.billing_invoice_transitions import InvoiceBilling

def test_invoice_lifecycle_checks_owner_and_idempotency():
    calls=[]
    status=['draft']
    def handler(request):
        calls.append(request)
        if request.method=='POST':
            status[0]='open' if request.url.path.endswith('/finalize') else 'void'
            assert request.headers['idempotency-key']
        return httpx.Response(200,json={'id':'in_123','customer':'cus_123','status':status[0]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=InvoiceBilling('test',lambda principal,customer,action:principal==1,
            success_url='https://example.org/ok',cancel_url='https://example.org/no',client=client)
        assert service.transition(1,'cus_123','in_123','finalize',request_id='a')['status']=='open'
        assert service.transition(1,'cus_123','in_123','finalize',request_id='a')['status']=='open'
        assert len([c for c in calls if c.method=='POST'])==1
        assert service.transition(1,'cus_123','in_123','void',request_id='b')['status']=='void'
        with pytest.raises(PermissionError):
            service.transition(2,'cus_123','in_123','void',request_id='c')
        with pytest.raises(ValueError):
            service.transition(1,'cus_123','in_123','mark_uncollectible',request_id='d')
