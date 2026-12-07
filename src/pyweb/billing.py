"""Stripe Checkout integration; provider-hosted payment pages, no card handling."""
import hashlib,hmac,json,time
import httpx
from sqlalchemy import String, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model
from .billing_subscriptions import StripeSubscriptions

class BillingEvent(Model):
    __tablename__='pyweb_billing_events'
    id:Mapped[str]=mapped_column(String(255),primary_key=True)
    kind:Mapped[str]=mapped_column(String(120))
    created:Mapped[int]=mapped_column(Integer)
class Subscription(Model):
    __tablename__='pyweb_subscriptions'
    id:Mapped[str]=mapped_column(String(255),primary_key=True)
    customer:Mapped[str]=mapped_column(String(255),index=True)
    status:Mapped[str]=mapped_column(String(40))
    event_time:Mapped[int]=mapped_column(Integer)

class StripeCheckout:
    def __init__(self,secret,prices,success_url,cancel_url,client=None):
        if not secret or not prices: raise ValueError('Configure Stripe credentials and allowed prices')
        if not all(url.startswith('https://') for url in (success_url,cancel_url)): raise ValueError('HTTPS return URLs required')
        self.secret,self.prices,self.success_url,self.cancel_url=secret,dict(prices),success_url,cancel_url
        self.client=client or httpx.Client(timeout=20,follow_redirects=False)
    def create(self,plan,customer,request_id,mode='subscription'):
        if plan not in self.prices or mode not in ('subscription','payment') or not customer or not request_id: raise ValueError('Invalid checkout')
        r=self.client.post('https://api.stripe.com/v1/checkout/sessions',auth=(self.secret,''),headers={'Idempotency-Key':request_id},data={'mode':mode,'customer':customer,'line_items[0][price]':self.prices[plan],'line_items[0][quantity]':'1','success_url':self.success_url,'cancel_url':self.cancel_url})
        r.raise_for_status(); result=r.json(); return {'id':result['id'],'url':result['url']}
    def cancel(self,subscription_id):
        if not subscription_id.startswith('sub_') or not subscription_id[4:].isalnum(): raise ValueError('Invalid subscription ID')
        r=self.client.post('https://api.stripe.com/v1/subscriptions/'+subscription_id,auth=(self.secret,''),data={'cancel_at_period_end':'true'}); r.raise_for_status(); return r.json()['status']

class StripeWebhooks:
    """Transactional event deduplication. Reconcile ambiguous same-second events with Stripe."""
    def __init__(self,db,secret):
        if not secret: raise ValueError('Webhook secret required')
        self.db,self.secret=db,secret.encode()
    def handle(self,body,signature,now=None):
        if len(body)>1024*1024: raise ValueError('Payload too large')
        parts=[p.split('=',1) for p in signature.split(',') if '=' in p]
        stamps=[v for k,v in parts if k=='t']; now=int(time.time()) if now is None else now
        if len(stamps)!=1: raise ValueError('Invalid signature')
        stamp=int(stamps[0]); expected=hmac.new(self.secret,str(stamp).encode()+b'.'+body,hashlib.sha256).hexdigest()
        if abs(now-stamp)>300 or not any(hmac.compare_digest(expected,v) for k,v in parts if k=='v1'): raise ValueError('Invalid signature')
        event=json.loads(body); eid,kind,created=event['id'],event['type'],int(event['created'])
        try:
            with self.db.transaction() as s:
                if s.get(BillingEvent,eid): return False
                s.add(BillingEvent(id=eid,kind=kind,created=created)); s.flush()
                if kind in ('customer.subscription.created','customer.subscription.updated','customer.subscription.deleted'):
                    obj=event['data']['object']; existing=s.get(Subscription,obj['id'],with_for_update=True)
                    if existing is None or created>existing.event_time:
                        s.merge(Subscription(id=obj['id'],customer=obj['customer'],status=obj['status'],event_time=created))
            return True
        except IntegrityError:
            with self.db.transaction() as s:
                if s.get(BillingEvent,eid): return False
            raise

def webhook_router(service):
    """Mount at a provider-only endpoint; authenticate via signed raw body."""
    from fastapi import APIRouter, Request, HTTPException
    from starlette.concurrency import run_in_threadpool
    router=APIRouter(prefix='/billing',tags=['billing'])
    @router.post('/stripe/webhook')
    async def webhook(request:Request):
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>1024*1024: raise HTTPException(413,'Payload too large')
            body.extend(chunk)
        try: processed=await run_in_threadpool(service.handle,bytes(body),request.headers.get('Stripe-Signature',''))
        except (ValueError,KeyError,TypeError): raise HTTPException(400,'Invalid webhook')
        return {'received':True,'processed':processed}
    return router
