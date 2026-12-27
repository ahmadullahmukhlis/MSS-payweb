"""Durable transaction projections separate from subscription entitlement state."""
from sqlalchemy import String,BigInteger,select,update
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model
from .cashier_paddle import _id,verify_webhook
from .paddle_subscriptions import event_time
from .persistent_webhook_inbox import consume
class PaddlePayment(Model):
    __tablename__="pyweb_paddle_payments"
    id:Mapped[str]=mapped_column(String(30),primary_key=True)
    customer:Mapped[str]=mapped_column(String(30),index=True)
    status:Mapped[str]=mapped_column(String(20))
    currency:Mapped[str]=mapped_column(String(3))
    total_minor:Mapped[int]=mapped_column(BigInteger)
    event_us:Mapped[int]=mapped_column(BigInteger)
class Payments:
    def __init__(self,db,secret):
        if not isinstance(secret,bytes) or not secret:raise ValueError("Secret required")
        self.db,self.secret=db,secret
    def handle(self,body,signature,*,now=None):
        event=verify_webhook(body,signature,self.secret,now=now)
        if event["event_type"] not in ("transaction.completed","transaction.paid","transaction.payment_failed","transaction.past_due","transaction.updated","transaction.canceled","transaction.billed","transaction.created","transaction.ready"):return False
        r=event["data"];identity=_id(r.get("id"),"txn");customer=_id(r.get("customer_id"),"ctm")
        details=r.get('details')
        if not isinstance(details,dict) or not isinstance(details.get('totals'),dict):raise ValueError('Invalid transaction totals')
        status=r.get('status');currency=r.get('currency_code');total=details['totals'].get('total')
        if status not in ("draft","ready","billed","paid","completed","canceled","past_due") or not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper() or not isinstance(total,str) or not total.isascii() or not total.isdecimal() or len(total)>18:raise ValueError("Invalid transaction")
        values={"status":status,"currency":currency,"total_minor":int(total),"event_us":event_time(event.get("occurred_at"))}
        def project(s,event):
            old=s.get(PaddlePayment,identity,with_for_update=True)
            if old is None:s.add(PaddlePayment(id=identity,customer=customer,**values));s.flush()
            elif old.customer!=customer:raise ValueError("Owner changed")
            elif old.event_us<values["event_us"]:
                s.execute(update(PaddlePayment).where(PaddlePayment.id==identity,PaddlePayment.event_us<values["event_us"]).values(**values))
            elif old.event_us==values["event_us"] and any(getattr(old,k)!=v for k,v in values.items()):raise ValueError("Conflicting event")
        for attempt in range(2):
            try:
                with self.db.transaction() as s:return consume(s,"paddle-payments",event["event_id"],event,project)
            except IntegrityError:
                if attempt:raise
    def get(self,customer,identity):
        _id(customer,"ctm");_id(identity,"txn")
        with self.db.transaction() as s:
            r=s.scalar(select(PaddlePayment).where(PaddlePayment.id==identity,PaddlePayment.customer==customer))
            return None if r is None else {"id":r.id,"status":r.status,"currency":r.currency,"total_minor":r.total_minor}

    def page(self,customer,*,limit=20,after=None,status=None,currency=None):
        _id(customer,'ctm')
        if type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid payment limit')
        conditions=[PaddlePayment.customer==customer]
        if after is not None:conditions.append(PaddlePayment.id>_id(after,'txn'))
        if status is not None:
            if not isinstance(status,str) or status not in ('draft','ready','billed','paid','completed','canceled','past_due'):raise ValueError('Invalid payment status')
            conditions.append(PaddlePayment.status==status)
        if currency is not None:
            import re
            if not isinstance(currency,str) or not re.fullmatch(r'[A-Z]{3}',currency):raise ValueError('Invalid currency')
            conditions.append(PaddlePayment.currency==currency)
        with self.db.transaction() as s:
            rows=s.scalars(select(PaddlePayment).where(*conditions).order_by(PaddlePayment.id).limit(limit+1)).all()
            data=[{'id':r.id,'status':r.status,'currency':r.currency,'total_minor':r.total_minor} for r in rows[:limit]]
        return {'data':data,'next_after':data[-1]['id'] if len(rows)>limit else None}
