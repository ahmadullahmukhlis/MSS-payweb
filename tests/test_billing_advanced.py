import httpx
import pytest
from urllib.parse import parse_qs
from pyweb import Database
from pyweb.billing import Subscription
from pyweb.billing_advanced import StripeBilling,BillingError


@pytest.fixture
def setup():
    calls=[]
    responses=[]
    def handler(request):
        calls.append(request)
        status,body=responses.pop(0)
        return httpx.Response(status,json=body)
    def policy(user,customer,action):return user=='operator' and customer in (None,'cus_a')
    with httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=True) as client:
        yield StripeBilling('sk_test_dummy',policy,success_url='https://app.test/done',cancel_url='https://app.test/cancel',client=client),calls,responses


def queue(responses,*rows):responses.extend((200,row) for row in rows)
def data(req):return parse_qs(req.content.decode())
def page(*rows,more=False):return {'data':list(rows),'has_more':more}
def owned(ident,**kw):return {'id':ident,'customer':'cus_a',**kw}


def test_customer_and_setup(setup):
    s,c,r=setup;queue(r,{'id':'cus_a'},owned('cs_test_a',mode='setup',url='https://checkout.stripe.com/c/pay/test'))
    assert s.create_customer('operator',account_key='account_1',request_id='create')['id']=='cus_a'
    assert s.setup_checkout('operator','cus_a',request_id='setup')['id']=='cs_test_a'
    assert c[0].url.path=='/v1/customers' and c[1].url.path=='/v1/checkout/sessions'
    assert data(c[1])['mode']==['setup'] and data(c[1])['customer']==['cus_a']
    assert c[0].headers['Idempotency-Key']!=c[1].headers['Idempotency-Key']
    queue(r,owned('cs_test_a',mode='setup',url='https://checkout.stripe.com.evil.test'))
    with pytest.raises(ValueError):s.setup_checkout('operator','cus_a',request_id='bad')


def test_methods_and_default(setup):
    s,c,r=setup;queue(r,page(owned('pm_a',type='card',card={'fingerprint':'private'}),more=True),owned('pm_a'),{'id':'cus_a','invoice_settings':{'default_payment_method':'pm_a'}})
    assert s.payment_methods('operator','cus_a',limit=1)=={'data':[{'id':'pm_a','type':'card'}],'next_after':'pm_a'}
    assert s.default_payment_method('operator','cus_a','pm_a',request_id='default')['default_payment_method']=='pm_a'
    assert c[0].url.params['type']=='card' and c[0].url.params['customer']=='cus_a'
    assert data(c[-1])=={'invoice_settings[default_payment_method]':['pm_a']}


def test_quantity(setup):
    s,c,r=setup;queue(r,owned('sub_a',items={'has_more':False,'data':[{'id':'si_a'}]}),owned('sub_a',status='active',cancel_at_period_end=False))
    assert s.quantity('operator','cus_a','sub_a',3,proration='none',request_id='quantity')['status']=='active'
    assert data(c[-1])=={'items[0][id]':['si_a'],'items[0][quantity]':['3'],'proration_behavior':['none'],'payment_behavior':['error_if_incomplete']}
    with pytest.raises(ValueError):s.quantity('operator','cus_a','sub_a',True,proration='none',request_id='x')


def test_invoice_list_get_pay(setup):
    s,c,r=setup;invoice=owned('in_a',status='open',amount_due=500,currency='usd',customer_email='private')
    queue(r,page(invoice,more=True),invoice,invoice,{**invoice,'status':'paid'}, {**invoice,'status':'paid'})
    assert s.invoices('operator','cus_a',after='in_previous')['next_after']=='in_a'
    assert c[0].url.params['starting_after']=='in_previous'
    assert 'customer_email' not in s.invoice('operator','cus_a','in_a')
    assert s.pay_invoice('operator','cus_a','in_a',request_id='pay')['status']=='paid'
    assert c[-1].url.path=='/v1/invoices/in_a/pay'
    assert s.pay_invoice('operator','cus_a','in_a',request_id='pay')['status']=='paid'
    assert c[-1].method=='GET'


def test_payment_refund_and_list(setup):
    s,c,r=setup;payment=owned('pi_a',status='succeeded',amount_received=1000,client_secret='private');refund={'id':'re_a','payment_intent':'pi_a','amount':200,'status':'pending'}
    queue(r,payment,payment,refund,payment,{**refund,'amount':800},payment,page(refund))
    assert 'client_secret' not in s.payment('operator','cus_a','pi_a')
    assert s.refund('operator','cus_a','pi_a',amount=200,request_id='partial')['status']=='pending'
    assert data(c[-1])=={'payment_intent':['pi_a'],'amount':['200']}
    assert s.refund('operator','cus_a','pi_a',request_id='remaining')['amount']==800
    assert data(c[-1])=={'payment_intent':['pi_a']}
    assert s.refunds('operator','cus_a','pi_a')['data'][0]['id']=='re_a'
    assert c[-1].url.params['payment_intent']=='pi_a'


def test_policy_and_ownership_fail_closed(setup):
    s,c,r=setup
    for principal,customer in [('other','cus_a'),('operator','cus_b'),('operator',None)]:
        with pytest.raises(PermissionError):s.invoices(principal,customer)
    assert not c
    queue(r,{'id':'pi_a','customer':'cus_b'},page({'id':'in_a','customer':'cus_b'}))
    with pytest.raises(PermissionError):s.refund('operator','cus_a','pi_a',request_id='x')
    with pytest.raises(PermissionError):s.invoices('operator','cus_a')
    assert all(req.method=='GET' for req in c)
    s.authorize=lambda *_:1
    with pytest.raises(PermissionError):s.invoices('operator','cus_a')
    async def policy(*_):return True
    s.authorize=policy
    with pytest.raises(TypeError):s.invoices('operator','cus_a')


def test_provider_error_and_idempotency(setup):
    s,c,r=setup;payment=owned('pi_a',status='succeeded',amount_received=100)
    queue(r,payment);r.append((500,{'error':{'message':'private secret'}}));queue(r,payment,{'id':'re_a','payment_intent':'pi_a'})
    with pytest.raises(BillingError) as error:s.refund('operator','cus_a','pi_a',request_id='retry')
    assert 'private' not in str(error.value)
    s.refund('operator','cus_a','pi_a',request_id='retry')
    assert c[1].headers['Idempotency-Key']==c[3].headers['Idempotency-Key']
    assert c[1].headers['Stripe-Version']=='2024-06-20'
    r.append((302,{}))
    with pytest.raises(BillingError):s.invoices('operator','cus_a')
    queue(r,payment)
    with pytest.raises(ValueError):s.refund('operator','cus_a','pi_a',amount=101,request_id='bad')
    assert c[-1].method=='GET'


def test_reconcile_bounded_readonly(setup,tmp_path):
    s,c,r=setup;db=Database('sqlite:///'+str(tmp_path/'billing.db'));Subscription.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([Subscription(id='sub_a',customer='cus_a',status='active',event_time=1),Subscription(id='sub_b',customer='cus_a',status='active',event_time=2),Subscription(id='sub_other',customer='cus_b',status='active',event_time=1)])
        queue(r,page(owned('sub_a',status='past_due'),more=True),page(owned('sub_c',status='active')))
        report=s.reconcile('operator','cus_a',db)
        assert report=={'missing_local':['sub_c'],'missing_provider':['sub_b'],'status_mismatches':[{'id':'sub_a','local':'active','provider':'past_due'}],'local_count':2,'provider_count':2}
        assert c[-1].url.params['starting_after']=='sub_a'
        assert all(req.method=='GET' for req in c)
        with db.transaction() as session:assert session.get(Subscription,'sub_a').status=='active'
        queue(r,page(owned('sub_a',status='active'),more=True))
        with pytest.raises(BillingError,match='Incomplete'):s.reconcile('operator','cus_a',db,max_pages=1)
    finally:db.engine.dispose()
