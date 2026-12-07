from urllib.parse import parse_qs
import httpx
import pytest
from pyweb.billing import StripeSubscriptions


def make(handler):
    return StripeSubscriptions('sk_test_example',{'monthly':'price_monthly','yearly':'price_yearly'},
        'https://app.example/billing',client=httpx.Client(transport=httpx.MockTransport(handler)))


def response(customer='cus_a',items=None):
    return {'id':'sub_a','customer':customer,'status':'active','cancel_at_period_end':False,
            'items':{'data':items if items is not None else [{'id':'si_a','quantity':3}],'has_more':False}}


def test_portal_and_idempotency():
    def handler(req):
        assert req.url.path=='/v1/billing_portal/sessions'
        assert req.headers['Idempotency-Key']=='portal-1'
        assert parse_qs(req.content.decode())=={'customer':['cus_a'],'return_url':['https://app.example/billing']}
        return httpx.Response(200,json={'id':'bps_a','url':'https://billing.stripe.com/p/session/test'})
    assert make(handler).portal('cus_a','portal-1')['id']=='bps_a'
    with pytest.raises(ValueError):
        make(lambda _:httpx.Response(200,json={'id':'bps_a','url':'https://billing.stripe.com.evil.example'})).portal('cus_a','portal-2')


def test_plan_change_preserves_quantity():
    seen=[]
    def handler(req):
        seen.append(req.method)
        if req.method=='GET':return httpx.Response(200,json=response())
        assert req.url.path=='/v1/subscriptions/sub_a'
        assert req.headers['Idempotency-Key']=='swap-1'
        assert parse_qs(req.content.decode())=={'items[0][id]':['si_a'],'items[0][price]':['price_yearly'],
            'items[0][quantity]':['3'],'proration_behavior':['none'],'payment_behavior':['error_if_incomplete']}
        return httpx.Response(200,json=response())
    assert make(handler).change_plan('cus_a','sub_a','yearly',proration='none',request_id='swap-1')['status']=='active'
    assert seen==['GET','POST']


def test_foreign_subscription_never_mutated():
    seen=[]
    def handler(req):
        seen.append(req.method)
        return httpx.Response(200,json=response('cus_b'))
    service=make(handler)
    with pytest.raises(PermissionError):
        service.set_cancel_at_period_end('cus_a','sub_a',cancel=True,request_id='cancel-1')
    with pytest.raises(PermissionError):
        service.change_plan('cus_a','sub_a','yearly',proration='none',request_id='swap-2')
    assert seen==['GET','GET']


def test_cancellation_and_resume():
    seen=[]
    def handler(req):
        if req.method=='GET':return httpx.Response(200,json=response())
        flag=parse_qs(req.content.decode())['cancel_at_period_end'][0]
        seen.append((flag,req.headers['Idempotency-Key']))
        return httpx.Response(200,json={**response(),'cancel_at_period_end':flag=='true'})
    service=make(handler)
    assert service.set_cancel_at_period_end('cus_a','sub_a',cancel=True,request_id='cancel-1')['cancel_at_period_end']
    assert not service.set_cancel_at_period_end('cus_a','sub_a',cancel=False,request_id='resume-1')['cancel_at_period_end']
    assert seen==[('true','cancel-1'),('false','resume-1')]


def test_unsupported_plans_and_items():
    seen=[]
    def handler(req):
        seen.append(req.method)
        return httpx.Response(200,json=response(items=[{'id':'si_a'},{'id':'si_b'}]))
    service=make(handler)
    for plan,proration in [('unknown','none'),('yearly','unknown')]:
        with pytest.raises(ValueError):
            service.change_plan('cus_a','sub_a',plan,proration=proration,request_id='swap')
    assert seen==[]
    with pytest.raises(ValueError):
        service.change_plan('cus_a','sub_a','yearly',proration='none',request_id='swap')
    assert seen==['GET']
