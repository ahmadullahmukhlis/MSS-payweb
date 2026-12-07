"""Signed financial event projections and a balanced gross-movement journal."""
import hashlib
import hmac
import json
import re
import time
from sqlalchemy import BigInteger, Boolean, ForeignKey, String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .billing import BillingEvent, Subscription
from .billing_advanced import identifier


class FinancialRecord(Model):
    __tablename__ = 'pyweb_financial_records'
    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    customer: Mapped[str | None] = mapped_column(String(255), index=True)
    payment: Mapped[str | None] = mapped_column(String(255), index=True)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(40))
    amount: Mapped[int] = mapped_column(BigInteger)
    received: Mapped[int] = mapped_column(BigInteger)
    event_time: Mapped[int] = mapped_column(BigInteger)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)


class JournalMovement(Model):
    __tablename__ = 'pyweb_billing_movements'
    event_id: Mapped[str] = mapped_column(ForeignKey('pyweb_billing_events.id'), primary_key=True)
    record_id: Mapped[str] = mapped_column(ForeignKey('pyweb_financial_records.id'), index=True)
    currency: Mapped[str] = mapped_column(String(3))
    amount: Mapped[int] = mapped_column(BigInteger)
    debit: Mapped[str] = mapped_column(String(32))
    credit: Mapped[str] = mapped_column(String(32))


EVENTS = {
    **dict.fromkeys(('invoice.created','invoice.finalized','invoice.updated','invoice.paid','invoice.payment_failed','invoice.payment_succeeded','invoice.payment_action_required','invoice.voided','invoice.marked_uncollectible'),'invoice'),
    **dict.fromkeys(('payment_intent.created','payment_intent.processing','payment_intent.requires_action','payment_intent.payment_failed','payment_intent.succeeded','payment_intent.canceled','payment_intent.amount_capturable_updated'),'payment'),
    **dict.fromkeys(('refund.created','refund.updated','refund.failed','charge.refund.updated'),'refund'),
}
STATES = {'invoice': {'draft','open','paid','void','uncollectible'},
          'payment': {'requires_payment_method','requires_confirmation','requires_action','processing','requires_capture','canceled','succeeded'},
          'refund': {'pending','requires_action','succeeded','failed','canceled'}}


def minor(value):
    if type(value) is not int or not 0 <= value <= 10**15: raise ValueError('Invalid amount')
    return value


def projection(kind,obj):
    if not isinstance(obj,dict):raise ValueError('Invalid financial object')
    object_type,prefix={'invoice':('invoice','in'),'payment':('payment_intent','pi'),'refund':('refund','re')}[kind]
    if obj.get('object')!=object_type:raise ValueError('Unexpected object type')
    ident=identifier(obj.get('id'),prefix)
    customer=obj.get('customer') if kind!='refund' else None
    if customer is not None:identifier(customer,'cus')
    payment=ident if kind=='payment' else obj.get('payment_intent')
    if payment is not None:identifier(payment,'pi')
    currency=obj.get('currency');status=obj.get('status')
    if not isinstance(currency,str) or not re.fullmatch(r'[a-z]{3}',currency) or not isinstance(status,str) or status not in STATES[kind]:raise ValueError('Invalid financial object')
    amount=minor(obj['amount_due'] if kind=='invoice' else obj['amount'])
    received=minor(obj['amount_paid'] if kind=='invoice' else obj['amount_received'] if kind=='payment' else 0)
    return dict(id=ident,kind=kind,customer=customer,payment=payment,currency=currency,status=status,amount=amount,received=received)


def movement(kind,status,amount,received):
    if status!='succeeded':return 0
    return received if kind=='payment' else -amount if kind=='refund' else 0


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key')
        out[k]=v
    return out


def invalid_constant(value):raise ValueError('Nonfinite JSON')


class FinancialWebhooks:
    """Replace the legacy webhook handler; single account and mode per database."""
    def __init__(self,db,secret,*,livemode=False,api_version='2024-06-20'):
        if not isinstance(secret,str) or not secret or type(livemode) is not bool:raise ValueError('Invalid webhook settings')
        self.db,self.secret,self.livemode,self.api_version=db,secret.encode(),livemode,api_version

    def handle(self,body,signature,now=None):
        if not isinstance(body,bytes) or len(body)>1048576 or not isinstance(signature,str) or len(signature)>8192:raise ValueError('Invalid webhook')
        parts=[p.split('=',1) for p in signature.split(',') if '=' in p]
        stamps=[v for k,v in parts if k=='t'];now=int(time.time()) if now is None else now
        if len(stamps)!=1 or not re.fullmatch(r'[0-9]{1,12}',stamps[0]):raise ValueError('Invalid signature')
        stamp=int(stamps[0]);expected=hmac.new(self.secret,stamps[0].encode()+b'.'+body,hashlib.sha256).hexdigest()
        if abs(now-stamp)>300 or not any(re.fullmatch(r'[a-f0-9]{64}',v) and hmac.compare_digest(expected,v) for k,v in parts if k=='v1'):raise ValueError('Invalid signature')
        try:event=json.loads(body,object_pairs_hook=unique,parse_constant=invalid_constant)
        except (RecursionError,UnicodeError):raise ValueError('Invalid JSON') from None
        if not isinstance(event,dict) or event.get('livemode') is not self.livemode or event.get('api_version')!=self.api_version or event.get('account') is not None:raise ValueError('Unexpected webhook environment')
        eid=identifier(event.get('id'),'evt');kind=event.get('type');created=event.get('created')
        if not isinstance(kind,str) or not re.fullmatch(r'[a-z0-9_.]{1,120}',kind) or type(created) is not int or not 0<=created<=2147483647 or created>now+300:raise ValueError('Invalid event metadata')
        try:
            with self.db.transaction() as s:
                if s.get(BillingEvent,eid):return False
                s.add(BillingEvent(id=eid,kind=kind,created=created));s.flush()
                if kind in EVENTS:
                    values=projection(EVENTS[kind],event['data']['object']);self._project(s,eid,created,values)
                elif kind in ('customer.subscription.created','customer.subscription.updated','customer.subscription.deleted'):
                    obj=event['data']['object'];ident=identifier(obj.get('id'),'sub');customer=identifier(obj.get('customer'),'cus');status=obj['status']
                    if not isinstance(status,str) or not re.fullmatch(r'[a-z_]{1,40}',status):raise ValueError('Invalid subscription status')
                    row=s.get(Subscription,ident,with_for_update=True)
                    if row is not None and row.customer!=customer:raise ValueError('Subscription owner changed')
                    if row is None or created>row.event_time:s.merge(Subscription(id=ident,customer=customer,status=status,event_time=created))
            return True
        except IntegrityError:
            with self.db.transaction() as s:
                if s.get(BillingEvent,eid):return False
            raise

    def _project(self,s,eid,created,values):
        row=s.get(FinancialRecord,values['id'],with_for_update=True)
        previous=0
        if row is not None:
            if row.kind!=values['kind'] or row.currency!=values['currency'] or (row.customer is not None and row.customer!=values['customer']) or (row.payment is not None and row.payment!=values['payment']):raise ValueError('Financial identity changed')
            if created<row.event_time:return
            if created==row.event_time:
                if any(getattr(row,k)!=v for k,v in values.items()):row.needs_review=True
                return
            previous=movement(row.kind,row.status,row.amount,row.received)
            for k,v in values.items():setattr(row,k,v)
            row.event_time=created
        else:
            row=FinancialRecord(**values,event_time=created,needs_review=False);s.add(row)
        delta=movement(row.kind,row.status,row.amount,row.received)-previous
        if delta:
            s.flush()
            debit,credit=('stripe_clearing','customer_receipts') if delta>0 else ('customer_receipts','stripe_clearing')
            s.add(JournalMovement(event_id=eid,record_id=row.id,currency=row.currency,amount=abs(delta),debit=debit,credit=credit))
