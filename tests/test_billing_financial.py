import hashlib
import hmac
import json
from urllib.parse import parse_qs
import httpx
import pytest
from sqlalchemy import select
from pyweb import Database
from pyweb.billing import BillingEvent, Subscription
from pyweb.billing_financial import FinancialWebhooks, FinancialRecord, JournalMovement
from pyweb.billing_commerce import StripeCommerce
from pyweb.billing_advanced import BillingError


@pytest.fixture
def db(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'billing.db'))
    tables=[BillingEvent.__table__,Subscription.__table__,FinancialRecord.__table__,JournalMovement.__table__]
    for table in tables:table.create(db.engine)
    yield db
    db.engine.dispose()


def send(webhook,eid,kind,obj,created=100,**metadata):
    body=json.dumps({'id':'evt_'+eid,'type':kind,'created':created,'livemode':False,'api_version':'2024-06-20','data':{'object':obj},**metadata}).encode()
    sig=hmac.new(b'webhook-secret',b'200.'+body,hashlib.sha256).hexdigest()
    return webhook.handle(body,'t=200,v1='+sig,now=200)


def payment(**kw):return {'object':'payment_intent','id':'pi_a','customer':'cus_a','currency':'usd','status':'succeeded','amount':1000,'amount_received':1000,**kw}
def refund(**kw):return {'object':'refund','id':'re_a','payment_intent':'pi_a','currency':'usd','status':'succeeded','amount':300,**kw}
def invoice(**kw):return {'object':'invoice','id':'in_a','customer':'cus_a','currency':'usd','status':'open','amount_due':1000,'amount_paid':0,'payment_intent':'pi_a',**kw}


def test_signed_projection_dedup_and_balanced_journal(db):
    w=FinancialWebhooks(db,'webhook-secret')
    assert send(w,'refund','refund.created',refund())
    assert send(w,'payment','payment_intent.succeeded',payment(client_secret='private'))
    assert not send(w,'payment','payment_intent.succeeded',payment())
    assert send(w,'invoice','invoice.payment_failed',invoice())
    assert send(w,'paid','invoice.paid',invoice(status='paid',amount_paid=1000),101)
    with db.transaction() as s:
        assert s.get(FinancialRecord,'in_a').status=='paid'
        assert s.get(FinancialRecord,'pi_a').received==1000
        assert s.get(FinancialRecord,'re_a').payment=='pi_a'
        rows=s.scalars(select(JournalMovement)).all()
        assert len(rows)==2
        assert sum(x.amount for x in rows if x.debit=='stripe_clearing')==1000
        assert sum(x.amount for x in rows if x.credit=='stripe_clearing')==300
        assert all(x.debit!=x.credit for x in rows)
        assert 'private' not in str(s.get(FinancialRecord,'pi_a').to_dict())


def test_ordering_ambiguity_reversal_and_rollback(db):
    w=FinancialWebhooks(db,'webhook-secret')
    send(w,'first','refund.created',refund(),100)
    send(w,'old','refund.updated',refund(status='pending'),99)
    send(w,'ambiguous','refund.updated',refund(status='pending'),100)
    send(w,'failed','refund.failed',refund(status='failed'),101)
    with pytest.raises(ValueError):send(w,'bad','refund.updated',refund(currency='eur'),102)
    with db.transaction() as s:
        row=s.get(FinancialRecord,'re_a');assert row.status=='failed' and row.needs_review
        assert s.get(BillingEvent,'evt_bad') is None
        rows=s.scalars(select(JournalMovement)).all()
        assert len(rows)==2 and sum(x.amount if x.debit=='stripe_clearing' else -x.amount for x in rows)==0


def test_environment_signature_validation_and_legacy_subscription(db):
    w=FinancialWebhooks(db,'webhook-secret')
    for extra in ({'livemode':True},{'api_version':'wrong'},{'account':'acct_other'}):
        with pytest.raises(ValueError):send(w,'wrong','payment_intent.succeeded',payment(),**extra)
    with pytest.raises(ValueError):w.handle(b'{}','t=200,v1='+'0'*64,now=200)
    with pytest.raises(ValueError):send(w,'bad_amount','payment_intent.succeeded',payment(amount_received=True))
    assert send(w,'sub','customer.subscription.updated',{'id':'sub_a','customer':'cus_a','status':'active'})
    with db.transaction() as s:
        assert s.get(Subscription,'sub_a').status=='active'
        assert s.get(BillingEvent,'evt_bad_amount') is None
        assert s.scalars(select(FinancialRecord)).all()==[]


@pytest.fixture
def commerce():
    calls=[];responses=[]
    def handler(req):
        calls.append(req);return httpx.Response(200,json=responses.pop(0))
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        yield StripeCommerce('test',lambda u,c,a:u=='admin' and c=='cus_a',success_url='https://app.test/ok',cancel_url='https://app.test/no',prices={'basic':'price_a','pro':'price_b'},coupons={'welcome':'coupon_a'},client=client),calls,responses


def test_invoice_pdf_recovery_and_ownership(commerce):
    s,c,r=commerce;obj=invoice(invoice_pdf='https://pay.stripe.com/invoice/test/pdf',hosted_invoice_url='https://invoice.stripe.com/i/test')
    r.extend([obj,obj,{**obj,'customer':'cus_b'},{**obj,'invoice_pdf':'https://pay.stripe.com.evil.test/pdf'}])
    assert s.invoice_pdf('admin','cus_a','in_a').endswith('/pdf')
    assert s.recover_invoice('admin','cus_a','in_a').endswith('/test')
    with pytest.raises(PermissionError):s.invoice_pdf('admin','cus_a','in_a')
    with pytest.raises(ValueError):s.invoice_pdf('admin','cus_a','in_a')
    with pytest.raises(PermissionError):s.recover_invoice('other','cus_a','in_a')
    assert len(c)==4 and all(x.method=='GET' for x in c)


def test_tax_discount_trial(commerce):
    s,c,r=commerce;sub={'id':'sub_a','customer':'cus_a','status':'active','trial_end':None}
    r.extend([sub,sub,sub,sub,sub,sub])
    s.automatic_tax('admin','cus_a','sub_a',enabled=True,request_id='tax')
    s.discount('admin','cus_a','sub_a',coupon='welcome',request_id='coupon')
    s.trial('admin','cus_a','sub_a',end='now',request_id='trial')
    assert parse_qs(c[1].content.decode())=={'automatic_tax[enabled]':['true']}
    assert parse_qs(c[3].content.decode())=={'discounts[0][coupon]':['coupon_a']}
    assert parse_qs(c[5].content.decode())['trial_end']==['now']
    assert len({c[i].headers['Idempotency-Key'] for i in (1,3,5)})==3
    with pytest.raises(ValueError):s.discount('admin','cus_a','sub_a',coupon='unapproved',request_id='x')
    with pytest.raises(ValueError):s.trial('admin','cus_a','sub_a',end=0,request_id='x')
    assert len(c)==6


def test_multi_item_replacement(commerce):
    s,c,r=commerce
    def item(i,usage='licensed'):return {'id':i,'price':{'recurring':{'usage_type':usage}}}
    sub={'id':'sub_a','customer':'cus_a','status':'active','items':{'has_more':False,'data':[item('si_a'),item('si_b')]}}
    r.extend([sub,sub,{**sub,'items':{'has_more':False,'data':[item('si_a','metered')]}}])
    s.replace_items('admin','cus_a','sub_a',[('si_a','basic',2),(None,'pro',1)],proration='none',request_id='replace')
    data=parse_qs(c[1].content.decode());assert data['items[0][id]']==['si_a'] and data['items[1][price]']==['price_b'] and data['items[2][id]']==['si_b'] and data['items[2][deleted]']==['true']
    with pytest.raises(ValueError):s.replace_items('admin','cus_a','sub_a',[(None,'basic',1)],proration='none',request_id='bad')
    assert c[-1].method=='GET'


def test_financial_reconciliation(commerce,db):
    s,c,r=commerce;w=FinancialWebhooks(db,'webhook-secret')
    send(w,'paid','payment_intent.succeeded',payment());send(w,'refund','refund.created',refund())
    remote={'data':[refund()],'has_more':False}
    r.extend([payment(),remote,payment(),{'data':[refund(status='failed')],'has_more':False},payment(),{'data':[refund()],'has_more':True}])
    result=s.reconcile_payment('admin','cus_a','pi_a',db)
    assert result=={'missing_local':[],'missing_provider':[],'mismatched':[],'needs_review':[],'journal_mismatches':[],'currency':'usd','provider_net_minor':700}
    with db.transaction() as session:session.get(JournalMovement,'evt_refund').amount=1
    result=s.reconcile_payment('admin','cus_a','pi_a',db)
    assert result['mismatched']==['re_a'] and result['journal_mismatches']==['re_a'] and result['provider_net_minor']==1000
    with pytest.raises(BillingError,match='Incomplete'):s.reconcile_payment('admin','cus_a','pi_a',db,max_pages=1)
    assert all(req.method=='GET' for req in c)
    with db.transaction() as session:assert session.get(FinancialRecord,'re_a').status=='succeeded'
