"""Optional customer-scoped commerce and financial comparison helpers."""
import re
import time
from sqlalchemy import select
from .billing_advanced import StripeBilling, BillingError, identifier, https_url, positive, summary
from .billing_financial import FinancialRecord, JournalMovement, projection, movement


class StripeCommerce(StripeBilling):
    def __init__(self,*args,prices=None,coupons=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.prices={k:identifier(v,'price') for k,v in (prices or {}).items()}
        self.coupons=dict(coupons or {})
        if any(not isinstance(v,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,240}',v) for v in self.coupons.values()):raise ValueError('Invalid coupon allowlist')

    def invoice_pdf(self,principal,customer,invoice):
        self._permit(principal,customer,'invoice_pdf')
        row=self._owned('/invoices',invoice,'in',customer)
        if row.get('status')=='draft' or not row.get('invoice_pdf'):raise ValueError('Invoice PDF unavailable')
        return https_url(row['invoice_pdf'],'pay.stripe.com')

    def recover_invoice(self,principal,customer,invoice):
        self._permit(principal,customer,'recover_invoice')
        row=self._owned('/invoices',invoice,'in',customer)
        if row.get('status')!='open' or not row.get('hosted_invoice_url'):raise ValueError('No open hosted invoice')
        return https_url(row['hosted_invoice_url'],'invoice.stripe.com')

    def _change(self,principal,customer,subscription,action,data,request_id):
        self._permit(principal,customer,action)
        key=self._key(customer,action,request_id)
        self._owned('/subscriptions',subscription,'sub',customer)
        result=self._call('POST','/subscriptions/'+subscription,data=data,key=key)
        if result.get('id')!=subscription or result.get('customer')!=customer:raise BillingError('Unexpected subscription response')
        return summary(result,('id','status','trial_end','cancel_at_period_end'))

    def automatic_tax(self,principal,customer,subscription,*,enabled,request_id):
        if type(enabled) is not bool:raise ValueError('Expected boolean tax setting')
        return self._change(principal,customer,subscription,'automatic_tax',{'automatic_tax[enabled]':str(enabled).lower()},request_id)

    def discount(self,principal,customer,subscription,*,coupon,request_id):
        if coupon not in self.coupons:raise ValueError('Coupon not approved')
        return self._change(principal,customer,subscription,'discount',{'discounts[0][coupon]':self.coupons[coupon]},request_id)

    def trial(self,principal,customer,subscription,*,end,request_id):
        now=int(time.time())
        if end!='now' and (type(end) is not int or not now<end<=now+365*86400):raise ValueError('Invalid trial end')
        return self._change(principal,customer,subscription,'trial',{'trial_end':str(end),'proration_behavior':'none','payment_behavior':'error_if_incomplete'},request_id)

    def replace_items(self,principal,customer,subscription,items,*,proration,request_id):
        """Replace the complete licensed-item set. Each item is (existing_id or None, plan, quantity)."""
        self._permit(principal,customer,'replace_items');key=self._key(customer,'replace_items',request_id)
        if proration not in ('none','create_prorations','always_invoice') or not isinstance(items,(list,tuple)) or not 1<=len(items)<=20:raise ValueError('Invalid item list')
        current=self._owned('/subscriptions',subscription,'sub',customer).get('items',{})
        rows=current.get('data')
        if current.get('has_more') is not False or not isinstance(rows,list) or not 1<=len(rows)<=20:raise ValueError('Incomplete existing items')
        existing=set()
        for row in rows:
            price=row.get('price',{});recurring=price.get('recurring') or {}
            if recurring.get('usage_type')!='licensed':raise ValueError('Metered or unsupported existing price')
            existing.add(identifier(row.get('id'),'si'))
        if len(existing)!=len(rows):raise BillingError('Duplicate subscription items')
        data={'proration_behavior':proration,'payment_behavior':'error_if_incomplete'};kept=set();prices=set()
        for i,(ident,plan,quantity) in enumerate(items):
            if plan not in self.prices or self.prices[plan] in prices:raise ValueError('Invalid or duplicate plan')
            prices.add(self.prices[plan]);positive(quantity,10000)
            if ident is not None:
                if ident not in existing or ident in kept:raise ValueError('Unknown or duplicate item')
                kept.add(ident);data[f'items[{i}][id]']=ident
            data[f'items[{i}][price]']=self.prices[plan];data[f'items[{i}][quantity]']=str(quantity)
        removed=sorted(existing-kept)
        if len(items)+len(removed)>20:raise ValueError('Too many item mutations')
        for i,ident in enumerate(removed,len(items)):
            data[f'items[{i}][id]']=ident;data[f'items[{i}][deleted]']='true'
        result=self._call('POST','/subscriptions/'+subscription,data=data,key=key)
        if result.get('id')!=subscription or result.get('customer')!=customer:raise BillingError('Unexpected subscription response')
        return summary(result,('id','status','cancel_at_period_end'))

    def reconcile_payment(self,principal,customer,payment,db,*,max_pages=10):
        self._permit(principal,customer,'reconcile_payment');positive(max_pages,100)
        remote_payment=projection('payment',self._owned('/payment_intents',payment,'pi',customer))
        remote={payment:remote_payment};after=None
        for _ in range(max_pages):
            page=self._page('/refunds','re',{'payment_intent':payment},100,after,lambda r:r.get('payment_intent')==payment,('id','object','payment_intent','currency','status','amount'))
            for obj in page['data']:
                values=projection('refund',obj)
                if values['id'] in remote:raise BillingError('Duplicate refund')
                remote[values['id']]=values
            after=page['next_after']
            if after is None:break
        if after is not None:raise BillingError('Incomplete refund reconciliation')
        if any(v['currency']!=remote_payment['currency'] for v in remote.values()):raise BillingError('Currency mismatch')
        with db.transaction() as s:
            rows=s.scalars(select(FinancialRecord).where(FinancialRecord.payment==payment,FinancialRecord.kind.in_(('payment','refund'))).limit(10001)).all()
            if len(rows)>10000:raise BillingError('Local record limit exceeded')
            if any(r.kind=='payment' and r.customer!=customer for r in rows):raise PermissionError('Local payment owner mismatch')
            local={r.id:r for r in rows}
            journal=s.scalars(select(JournalMovement).join(FinancialRecord,FinancialRecord.id==JournalMovement.record_id).where(FinancialRecord.payment==payment,FinancialRecord.kind.in_(('payment','refund'))).limit(100001)).all()
            if len(journal)>100000:raise BillingError('Journal limit exceeded')
            mismatches=[ident for ident in sorted(local.keys()&remote.keys()) if any(getattr(local[ident],k)!=v for k,v in remote[ident].items())]
            totals={}
            for row in journal:
                if (row.debit,row.credit) not in (('stripe_clearing','customer_receipts'),('customer_receipts','stripe_clearing')) or row.amount<=0:raise BillingError('Invalid journal movement')
                key=(row.record_id,row.currency);totals[key]=totals.get(key,0)+(row.amount if row.debit=='stripe_clearing' else -row.amount)
            journal_errors=sorted({r.id for r in rows if totals.get((r.id,r.currency),0)!=movement(r.kind,r.status,r.amount,r.received)}|{ident for ident,currency in totals if local[ident].currency!=currency})
            return {'missing_local':sorted(remote.keys()-local.keys()),'missing_provider':sorted(local.keys()-remote.keys()),'mismatched':mismatches,'needs_review':sorted(r.id for r in rows if r.needs_review),'journal_mismatches':journal_errors,'currency':remote_payment['currency'],'provider_net_minor':sum(movement(v['kind'],v['status'],v['amount'],v['received']) for v in remote.values())}
