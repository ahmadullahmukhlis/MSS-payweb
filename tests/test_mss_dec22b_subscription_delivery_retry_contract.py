from pyweb import event_subscription_patterns as m
import pytest
registry={'order.*':lambda v:v,'order.created':lambda v:v+1}
before=({'pattern':'order.created','ok':False,'error_type':'ValueError'},{'pattern':'order.*','ok':True,'result':1})

def test_subscription_delivery_index():
    assert len(m.subscription_delivery_index(before))==2

def test_subscription_delivery_merge():
    assert m.subscription_delivery_merge(before,[{'pattern':'order.created','ok':True,'result':2}])[0]['ok']

def test_subscription_retry_plan():
    assert tuple(m.subscription_retry_plan(registry,'order.created',before))==('order.created',)

def test_subscription_retry_failed():
    assert all(v['ok'] for v in m.subscription_retry_failed(registry,'order.created',1,before,actor=1,authorize=lambda *v:True))

def test_subscription_delivery_progress():
    assert m.subscription_delivery_progress(before,[{'pattern':'order.created','ok':True}])['recovered']==('order.created',)

def test_subscription_delivery_require_patterns():
    assert len(m.subscription_delivery_require_patterns(before,['order.created','order.*']))==2

def test_subscription_delivery_ratio():
    assert m.subscription_delivery_ratio(before)==.5

def test_subscription_delivery_require_ratio():
    assert m.subscription_delivery_require_ratio(before,.5)==before

def test_subscription_delivery_safe_document():
    assert 'result' not in m.subscription_delivery_safe_document(before)[1]

def test_subscription_delivery_digest():
    assert len(m.subscription_delivery_digest(before))==64
