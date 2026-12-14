import hashlib
import hmac
import json
import httpx
import pytest
from pyweb.cashier_paddle import PaddleBilling, verify_webhook

CUSTOMER = 'ctm_' + 'a' * 26
SUB = 'sub_' + 'b' * 26
PRICE = 'pri_' + 'c' * 26

def test_sandbox_checkout_and_subscription_ownership():
    calls = []
    def handler(request):
        calls.append(request)
        assert request.url.host == 'sandbox-api.paddle.com'
        assert request.headers['authorization'] == 'Bearer test-key'
        if request.url.path == '/transactions':
            assert json.loads(request.content)['items'] == [{'price_id': PRICE, 'quantity': 2}]
            return httpx.Response(201, json={'data': {'id': 'txn_'+'d'*26, 'customer_id': CUSTOMER}})
        return httpx.Response(200, json={'data': {'id': SUB, 'customer_id': CUSTOMER}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        billing = PaddleBilling('test-key', {'pro': PRICE}, client=client)
        billing.checkout(CUSTOMER, 'pro', quantity=2)
        billing.change(CUSTOMER, SUB, 'cancel')
        assert json.loads(calls[-1].content) == {'effective_from': 'next_billing_period'}
        with pytest.raises(PermissionError):
            billing.change('ctm_'+'z'*26, SUB, 'pause')
        assert len(calls) == 4
        with pytest.raises(ValueError):
            billing.checkout(CUSTOMER, 'unknown')

def test_verified_raw_body_and_replay_window():
    body = json.dumps({'event_id': 'evt_'+'e'*26, 'event_type': 'subscription.updated', 'data': {}}).encode()
    secret = b'webhook-key'
    digest = hmac.new(secret, b'100:' + body, hashlib.sha256).hexdigest()
    header = 'ts=100;h1=' + digest
    assert verify_webhook(body, header, secret, now=103)['event_type'] == 'subscription.updated'
    for invalid, timestamp in [(body+b' ', 100), (body, 106)]:
        with pytest.raises(ValueError):
            verify_webhook(invalid, header, secret, now=timestamp)
    with pytest.raises(ValueError):
        verify_webhook(body, header+';ts=100', secret, now=100)
