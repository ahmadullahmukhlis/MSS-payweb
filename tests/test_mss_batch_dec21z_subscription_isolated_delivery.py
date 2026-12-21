from pyweb import event_subscription_patterns as m
import pytest
def fail(v): raise ValueError('private')
r={'order.*':lambda v:v['id'],'order.created':fail}

def test_subscription_require_match():
    assert m.subscription_require_match(['order.*'],'order.created')==('order.*',)

def test_subscription_require_unique_best():
    assert m.subscription_require_unique_best(list(r),'order.created')=='order.created'

def test_subscription_require_coverage():
    assert m.subscription_require_coverage(['order.*'],['order.created'])['order.created']==('order.*',)

def test_subscription_dispatch_isolated():
    assert m.subscription_dispatch_isolated(r,'order.created',{'id':1})[1]['result']==1

def test_subscription_delivery_failures():
    assert m.subscription_delivery_failures(m.subscription_dispatch_isolated(r,'order.created',{'id':1}))==('order.created',)

def test_subscription_delivery_successes():
    assert m.subscription_delivery_successes(m.subscription_dispatch_isolated(r,'order.created',{'id':1}))==('order.*',)

def test_subscription_delivery_report():
    assert m.subscription_delivery_report(m.subscription_dispatch_isolated(r,'order.created',{'id':1}))['count']==2

def test_subscription_dispatch_unique():
    assert m.subscription_dispatch_unique({'order.*':lambda v:1},'order.created',{})==('order.*',1)

def test_subscription_dispatch_isolated_authorized():
    assert len(m.subscription_dispatch_isolated_authorized(r,'order.created',{'id':1},actor='a',authorize=lambda *v:True))==2

def test_subscription_require_delivery():
    assert m.subscription_require_delivery([{'pattern':'order.*','ok':True}])['count']==1

def test_payload_isolation():
    def mutate(v): v['id']=9
    report=m.subscription_dispatch_isolated({'order.created':mutate,'order.*':lambda v:v['id']},'order.created',{'id':1})
    assert report[1]['result']==1
