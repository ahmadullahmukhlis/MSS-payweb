import time
from sqlalchemy import String,Integer,select,update
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class DeliveryReceipt(Model):
    __tablename__="pyweb_delivery_receipts"
    id:Mapped[str]=mapped_column(String(64),primary_key=True)
    channel:Mapped[str]=mapped_column(String(80))
    status:Mapped[str]=mapped_column(String(20))
    updated:Mapped[int]=mapped_column(Integer)

class Receipts:
    def __init__(self,db):self.db=db
    def register(self,identity,channel):
        if not isinstance(identity,str) or not 1<=len(identity)<=64 or not isinstance(channel,str) or not 1<=len(channel)<=80:raise ValueError("Invalid receipt")
        with self.db.transaction() as s:s.add(DeliveryReceipt(id=identity,channel=channel,status="pending",updated=int(time.time())))
    def transition(self,identity,expected,target):
        if (expected,target) not in {("pending","accepted"),("pending","failed"),("accepted","delivered"),("accepted","failed"),("failed","pending")}:raise ValueError("Invalid transition")
        with self.db.transaction() as s:return s.execute(update(DeliveryReceipt).where(DeliveryReceipt.id==identity,DeliveryReceipt.status==expected).values(status=target,updated=int(time.time()))).rowcount==1
    def get(self,identity):
        with self.db.transaction() as s:
            row=s.get(DeliveryReceipt,identity)
            return None if row is None else {"channel":row.channel,"status":row.status,"updated":row.updated}

def validate_identity(identity):
    if not isinstance(identity,str) or not 1<=len(identity)<=64 or any(ord(c)<33 or ord(c)==127 for c in identity):raise ValueError("Invalid receipt identity")
    return identity

def allowed_targets(status):
    states={"pending":("accepted","failed"),"accepted":("delivered","failed"),"delivered":(),"failed":("pending",)}
    if status not in states:raise ValueError("Unknown receipt state")
    return states[status]

def validate_transition(expected,target):
    if target not in allowed_targets(expected):raise ValueError("Invalid transition")
    return expected,target

def receipt_snapshot(receipts,identity,*,actor,authorize):
    validate_identity(identity)
    if actor is None or not callable(authorize) or authorize(actor,identity) is not True:raise PermissionError("Receipt denied")
    row=receipts.get(identity)
    if row is None:raise LookupError("Receipt missing")
    allowed_targets(row["status"])
    return {"id":identity,"channel":row["channel"],"status":row["status"],"updated":row["updated"]}

def transition_authorized(receipts,identity,expected,target,*,actor,authorize):
    validate_identity(identity);validate_transition(expected,target)
    if actor is None or not callable(authorize) or authorize(actor,identity,expected,target) is not True:raise PermissionError("Transition denied")
    return receipts.transition(identity,expected,target)

def require_transition(receipts,identity,expected,target,**options):
    if transition_authorized(receipts,identity,expected,target,**options) is not True:raise RuntimeError("Receipt transition conflict")
    return target

def receipt_batch(receipts,ids,*,actor,authorize):
    if not isinstance(ids,(tuple,list)) or not 1<=len(ids)<=100:raise ValueError("Invalid receipt selection")
    ids=tuple(validate_identity(i) for i in ids)
    if len(set(ids))!=len(ids):raise ValueError("Duplicate receipt")
    return tuple(receipt_snapshot(receipts,i,actor=actor,authorize=authorize) for i in ids)

def receipt_counts(rows):
    from collections import Counter
    counts=Counter()
    for r in rows:
        allowed_targets(r["status"]);counts[r["status"]]+=1
    return dict(counts)

def receipt_report(receipts,ids,**options):
    rows=receipt_batch(receipts,ids,**options)
    return {"count":len(rows),"states":receipt_counts(rows),"retryable":tuple(r["id"] for r in rows if r["status"]=="failed")}

def retry_receipt(receipts,identity,*,actor,authorize,confirmed):
    if confirmed is not True:raise PermissionError("Retry not confirmed")
    return transition_authorized(receipts,identity,"failed","pending",actor=actor,authorize=authorize)
