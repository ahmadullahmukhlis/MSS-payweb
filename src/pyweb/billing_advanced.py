"""Explicitly authorized Stripe billing operations. No card collection or raw responses."""
import hashlib
import inspect
import json
import re
from urllib.parse import urlsplit
import httpx
from sqlalchemy import select
from .billing import Subscription


class BillingError(RuntimeError):
    """Sanitized provider or transport failure; never contains response secrets."""


def identifier(value, prefix):
    if not isinstance(value,str) or not re.fullmatch(prefix+r'_[A-Za-z0-9_]{1,240}',value):
        raise ValueError('Invalid Stripe identifier')
    return value


def positive(value, maximum):
    if type(value) is not int or not 1<=value<=maximum:raise ValueError('Invalid positive integer')
    return value


def https_url(value, host=None):
    if not isinstance(value,str) or len(value)>4096 or any(ord(c)<=32 or ord(c)==127 for c in value) or '\\' in value:
        raise ValueError('Invalid HTTPS URL')
    parsed=urlsplit(value)
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,443) or parsed.fragment or (host and parsed.hostname!=host):
        raise ValueError('Invalid HTTPS URL')
    return value


def summary(row, fields):
    out={}
    for name in fields:
        value=row.get(name)
        if value is not None and type(value) not in (str,int,bool):raise BillingError('Unexpected provider response')
        out[name]=value
    return out


class StripeBilling:
    def __init__(self,secret,authorize,*,success_url,cancel_url,client=None,api_version='2024-06-20'):
        if not isinstance(secret,str) or not secret or not callable(authorize):raise ValueError('Configure Stripe credentials and policy')
        self.secret,self.authorize=secret,authorize
        self.success_url=https_url(success_url);self.cancel_url=https_url(cancel_url)
        if not isinstance(api_version,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:\.[a-z]+)?',api_version):raise ValueError('Invalid Stripe API version')
        self.api_version=api_version;self.owned_client=client is None
        self.client=client if client is not None else httpx.Client(timeout=20,follow_redirects=False)

    def close(self):
        if self.owned_client:self.client.close()

    def _permit(self,principal,customer,action):
        if principal is None or (customer is None and action!='create_customer'):raise PermissionError('Billing access denied')
        if customer is not None:identifier(customer,'cus')
        decision=self.authorize(principal,customer,action)
        if inspect.isawaitable(decision):
            if inspect.iscoroutine(decision):decision.close()
            raise TypeError('Billing policy must be synchronous')
        if decision is not True:raise PermissionError('Billing access denied')

    def _key(self,scope,action,request_id):
        if not isinstance(request_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',request_id):raise ValueError('Invalid idempotency key')
        return hashlib.sha256(json.dumps([scope,action,request_id],separators=(',',':')).encode()).hexdigest()

    def _call(self,method,path,*,params=None,data=None,key=None):
        headers={'Stripe-Version':self.api_version}
        if key is not None:headers['Idempotency-Key']=key
        try:
            r=self.client.request(method,'https://api.stripe.com/v1'+path,params=params,data=data,auth=(self.secret,''),headers=headers,follow_redirects=False)
            r.raise_for_status();row=r.json()
        except (httpx.HTTPError,ValueError):raise BillingError('Stripe request failed; reconcile uncertain mutations before retrying') from None
        if not isinstance(row,dict):raise BillingError('Unexpected provider response')
        return row

    def _owned(self,path,ident,prefix,customer):
        identifier(ident,prefix)
        row=self._call('GET',path+'/'+ident)
        if row.get('id')!=ident or row.get('customer')!=customer:raise PermissionError('Provider object ownership mismatch')
        return row

    def _page(self,path,prefix,params,limit,after,check,fields):
        positive(limit,100);params={**params,'limit':limit}
        if after is not None:params['starting_after']=identifier(after,prefix)
        result=self._call('GET',path,params=params);rows=result.get('data');more=result.get('has_more')
        if not isinstance(rows,list) or len(rows)>limit or type(more) is not bool or (more and not rows):raise BillingError('Unexpected provider list')
        seen=set();out=[]
        for row in rows:
            if not isinstance(row,dict):raise BillingError('Unexpected provider object')
            ident=identifier(row.get('id'),prefix)
            if ident in seen or ident==after:raise BillingError('Invalid provider pagination')
            seen.add(ident)
            if not check(row):raise PermissionError('Provider object ownership mismatch')
            out.append(summary(row,fields))
        return {'data':out,'next_after':out[-1]['id'] if more else None}

    def create_customer(self,principal,*,account_key,request_id):
        self._permit(principal,None,'create_customer')
        if not isinstance(account_key,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',account_key):raise ValueError('Invalid trusted account key')
        row=self._call('POST','/customers',data={},key=self._key(account_key,'create_customer',request_id))
        return {'id':identifier(row.get('id'),'cus')}

    def setup_checkout(self,principal,customer,*,request_id):
        self._permit(principal,customer,'setup_checkout')
        row=self._call('POST','/checkout/sessions',data={'mode':'setup','customer':customer,'payment_method_types[0]':'card','success_url':self.success_url,'cancel_url':self.cancel_url},key=self._key(customer,'setup_checkout',request_id))
        if row.get('customer')!=customer or row.get('mode')!='setup':raise BillingError('Unexpected setup session')
        return {'id':identifier(row.get('id'),'cs'),'url':https_url(row.get('url'),'checkout.stripe.com')}

    def payment_methods(self,principal,customer,*,limit=20,after=None):
        self._permit(principal,customer,'payment_methods')
        return self._page('/payment_methods','pm',{'customer':customer,'type':'card'},limit,after,lambda r:r.get('customer')==customer and r.get('type')=='card',('id','type'))

    def default_payment_method(self,principal,customer,method,*,request_id):
        self._permit(principal,customer,'default_payment_method')
        key=self._key(customer,'default_payment_method',request_id)
        self._owned('/payment_methods',method,'pm',customer)
        row=self._call('POST','/customers/'+customer,data={'invoice_settings[default_payment_method]':method},key=key)
        if row.get('id')!=customer or not isinstance(row.get('invoice_settings'),dict) or row['invoice_settings'].get('default_payment_method')!=method:raise BillingError('Unexpected customer response')
        return {'id':customer,'default_payment_method':method}

    def quantity(self,principal,customer,subscription,quantity,*,proration,request_id):
        self._permit(principal,customer,'quantity');positive(quantity,10000)
        if proration not in ('none','create_prorations','always_invoice'):raise ValueError('Invalid proration')
        key=self._key(customer,'quantity',request_id)
        row=self._owned('/subscriptions',subscription,'sub',customer);items=row.get('items',{})
        if not isinstance(items,dict) or items.get('has_more') is not False or not isinstance(items.get('data'),list) or len(items['data'])!=1:raise ValueError('Expected single-item subscription')
        item=identifier(items['data'][0].get('id'),'si')
        result=self._call('POST','/subscriptions/'+subscription,data={'items[0][id]':item,'items[0][quantity]':str(quantity),'proration_behavior':proration,'payment_behavior':'error_if_incomplete'},key=key)
        if result.get('id')!=subscription or result.get('customer')!=customer:raise BillingError('Unexpected subscription response')
        return summary(result,('id','status','cancel_at_period_end'))

    INVOICE_FIELDS=('id','status','currency','amount_due','amount_paid','amount_remaining','created')
    PAYMENT_FIELDS=('id','status','currency','amount','amount_received','created')
    REFUND_FIELDS=('id','status','currency','amount','created','payment_intent')

    def invoices(self,principal,customer,*,limit=20,after=None):
        self._permit(principal,customer,'invoices')
        return self._page('/invoices','in',{'customer':customer},limit,after,lambda r:r.get('customer')==customer,self.INVOICE_FIELDS)

    def invoice(self,principal,customer,invoice):
        self._permit(principal,customer,'invoice')
        return summary(self._owned('/invoices',invoice,'in',customer),self.INVOICE_FIELDS)

    def pay_invoice(self,principal,customer,invoice,*,request_id):
        self._permit(principal,customer,'pay_invoice');key=self._key(customer,'pay_invoice',request_id)
        row=self._owned('/invoices',invoice,'in',customer)
        if row.get('status')=='paid':return summary(row,self.INVOICE_FIELDS)
        if row.get('status')!='open':raise ValueError('Only open invoices can be paid')
        result=self._call('POST','/invoices/'+invoice+'/pay',key=key)
        if result.get('id')!=invoice or result.get('customer')!=customer:raise BillingError('Unexpected invoice response')
        return summary(result,self.INVOICE_FIELDS)

    def payment(self,principal,customer,payment):
        self._permit(principal,customer,'payment')
        return summary(self._owned('/payment_intents',payment,'pi',customer),self.PAYMENT_FIELDS)

    def refund(self,principal,customer,payment,*,request_id,amount=None):
        self._permit(principal,customer,'refund');key=self._key(customer,'refund',request_id)
        if amount is not None:positive(amount,99999999)
        row=self._owned('/payment_intents',payment,'pi',customer)
        if row.get('status')!='succeeded':raise ValueError('Expected successful payment')
        if amount is not None and (type(row.get('amount_received')) is not int or amount>row['amount_received']):raise ValueError('Refund exceeds received amount')
        data={'payment_intent':payment}
        if amount is not None:data['amount']=amount
        result=self._call('POST','/refunds',data=data,key=key)
        if result.get('payment_intent')!=payment:raise BillingError('Unexpected refund response')
        identifier(result.get('id'),'re')
        return summary(result,self.REFUND_FIELDS)

    def refunds(self,principal,customer,payment,*,limit=20,after=None):
        self._permit(principal,customer,'refunds');self._owned('/payment_intents',payment,'pi',customer)
        return self._page('/refunds','re',{'payment_intent':payment},limit,after,lambda r:r.get('payment_intent')==payment,self.REFUND_FIELDS)

    def reconcile(self,principal,customer,db,*,max_pages=10):
        self._permit(principal,customer,'reconcile');positive(max_pages,100)
        remote={};after=None
        for _ in range(max_pages):
            page=self._page('/subscriptions','sub',{'customer':customer,'status':'all'},100,after,lambda r:r.get('customer')==customer,('id','status'))
            for row in page['data']:
                if row['id'] in remote:raise BillingError('Duplicate subscription across pages')
                remote[row['id']]=row['status']
            after=page['next_after']
            if after is None:break
        if after is not None:raise BillingError('Incomplete reconciliation; increase page budget')
        with db.transaction() as s:
            rows=s.execute(select(Subscription.id,Subscription.status).where(Subscription.customer==customer).limit(10001)).all()
        if len(rows)>10000:raise BillingError('Local reconciliation limit exceeded')
        local=dict(rows)
        return {'missing_local':sorted(remote.keys()-local.keys()),'missing_provider':sorted(local.keys()-remote.keys()),'status_mismatches':[{'id':ident,'local':local[ident],'provider':remote[ident]} for ident in sorted(local.keys()&remote.keys()) if local[ident]!=remote[ident]],'local_count':len(local),'provider_count':len(remote)}
