import time
from .orm_tools import sync_call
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

    def register_many(self,entries):
        if not isinstance(entries,dict) or not 1<=len(entries)<=100: raise ValueError('Invalid receipt batch')
        for identity,channel in entries.items():
            validate_identity(identity)
            if not isinstance(channel,str) or not 1<=len(channel)<=80 or any(ord(c)<32 or ord(c)==127 for c in channel): raise ValueError('Invalid channel')
        now=int(time.time())
        with self.db.transaction() as s: s.add_all([DeliveryReceipt(id=i,channel=c,status='pending',updated=now) for i,c in entries.items()])
        return len(entries)

    def get_many(self,identities):
        if not isinstance(identities,(list,tuple)) or len(identities)>100: raise ValueError('Invalid receipt selection')
        ids=tuple(map(validate_identity,identities))
        if len(set(ids))!=len(ids): raise ValueError('Duplicate receipt')
        with self.db.transaction() as s: rows={row.id:{'channel':row.channel,'status':row.status,'updated':row.updated} for row in s.scalars(select(DeliveryReceipt).where(DeliveryReceipt.id.in_(ids)))}
        return {i:rows[i] for i in ids if i in rows}

    def exists(self,identity):
        return self.get(validate_identity(identity)) is not None

    def state(self,identity):
        row=self.get(validate_identity(identity))
        return None if row is None else row['status']

    def accept(self,identity):
        return self.transition(validate_identity(identity),'pending','accepted')

    def deliver(self,identity):
        return self.transition(validate_identity(identity),'accepted','delivered')

    def retry(self,identity):
        return self.transition(validate_identity(identity),'failed','pending')

    def count(self,*,channel=None,status=None):
        from sqlalchemy import func
        if status is not None: allowed_targets(status)
        stmt=select(func.count()).select_from(DeliveryReceipt)
        if channel is not None: stmt=stmt.where(DeliveryReceipt.channel==channel)
        if status is not None: stmt=stmt.where(DeliveryReceipt.status==status)
        with self.db.transaction() as s: return s.scalar(stmt)

    def page(self,*,after=None,channel=None,status=None,limit=100):
        if type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid page size')
        stmt=select(DeliveryReceipt).order_by(DeliveryReceipt.id).limit(limit+1)
        if after is not None: stmt=stmt.where(DeliveryReceipt.id>validate_identity(after))
        if channel is not None: stmt=stmt.where(DeliveryReceipt.channel==channel)
        if status is not None: allowed_targets(status);stmt=stmt.where(DeliveryReceipt.status==status)
        with self.db.transaction() as s:
            rows=list(s.scalars(stmt));data=[{'id':v.id,'channel':v.channel,'status':v.status,'updated':v.updated} for v in rows[:limit]]
        return {'data':data,'next_after':data[-1]['id'] if len(rows)>limit else None}

    def prune_delivered(self,*,before,limit=100):
        from sqlalchemy import delete
        if type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid retention')
        with self.db.transaction() as s:
            ids=select(DeliveryReceipt.id).where(DeliveryReceipt.status=='delivered',DeliveryReceipt.updated<before).order_by(DeliveryReceipt.id).limit(limit)
            return s.execute(delete(DeliveryReceipt).where(DeliveryReceipt.id.in_(ids),DeliveryReceipt.status=='delivered',DeliveryReceipt.updated<before)).rowcount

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
    if actor is None or not callable(authorize) or sync_call(authorize,actor,identity) is not True:raise PermissionError("Receipt denied")
    row=receipts.get(identity)
    if row is None:raise LookupError("Receipt missing")
    allowed_targets(row["status"])
    return {"id":identity,"channel":row["channel"],"status":row["status"],"updated":row["updated"]}

def transition_authorized(receipts,identity,expected,target,*,actor,authorize):
    validate_identity(identity);validate_transition(expected,target)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,identity,expected,target) is not True:raise PermissionError("Transition denied")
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


def receipt_transition_plan(changes):
    if not isinstance(changes,(tuple,list)) or not 1<=len(changes)<=100:
        raise ValueError("Invalid receipt transition batch")
    result=[];seen=set()
    for row in changes:
        if not isinstance(row,(tuple,list)) or len(row)!=3:
            raise ValueError("Invalid receipt transition")
        identity,expected,target=row
        validate_identity(identity)
        if not isinstance(expected,str) or not isinstance(target,str):
            raise ValueError("Invalid receipt state")
        validate_transition(expected,target)
        if identity in seen:raise ValueError("Duplicate receipt")
        seen.add(identity)
        result.append((identity,expected,target))
    return tuple(sorted(result))

def _authorized_transition_plan(receipts,changes,actor,authorize):
    if not isinstance(receipts,Receipts) or not callable(authorize):
        raise TypeError("Receipt service and policy required")
    rows=receipt_transition_plan(changes)
    if actor is None or any(sync_call(authorize,actor,*row) is not True for row in rows):
        raise PermissionError("Receipt transition denied")
    return rows

def preview_receipt_transitions(receipts,changes,*,actor,authorize):
    rows=_authorized_transition_plan(receipts,changes,actor,authorize)
    stored=receipts.get_many([row[0] for row in rows])
    result=tuple({"id":identity,"expected":expected,"target":target,
                  "current":stored.get(identity,{}).get("status"),
                  "matches":stored.get(identity,{}).get("status")==expected}
                 for identity,expected,target in rows)
    return {"ready":all(row["matches"] for row in result),"changes":result}

def transition_receipts_atomic(receipts,changes,*,actor,authorize,confirmed=False,now=None):
    """Apply every authorized state transition or roll back the entire batch."""
    rows=_authorized_transition_plan(receipts,changes,actor,authorize)
    if confirmed is not True:raise PermissionError("Transition confirmation required")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<=2147483647:
        raise ValueError("Invalid receipt timestamp")
    class Conflict(Exception):pass
    try:
        with receipts.db.transaction() as session:
            for identity,expected,target in rows:
                changed=session.execute(update(DeliveryReceipt)
                    .where(DeliveryReceipt.id==identity,DeliveryReceipt.status==expected)
                    .values(status=target,updated=stamp)).rowcount
                if changed!=1:raise Conflict()
    except Conflict:
        return False
    return True
