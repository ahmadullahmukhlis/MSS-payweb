import json
from copy import deepcopy
from .orm_tools import sync_call,savepoint
from .http_json_body_strict import decode_strict_json
from .cache_json_codec import canonical_cache_bytes
from sqlalchemy import String,Text,Integer,select,update,delete,func
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class OutboxEvent(Model):
    __tablename__="pyweb_event_outbox"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(160))
    payload:Mapped[str]=mapped_column(Text)
    delivered:Mapped[int]=mapped_column(Integer,default=0)

class EventOutbox:
    def __init__(self,db,events):
        self.db,self.events=db,events
    def enqueue(self,session,name,payload):
        if not isinstance(name,str) or not 1<=len(name)<=160 or any(ord(c)<32 or ord(c)==127 for c in name):raise ValueError("Invalid event")
        canonical_cache_bytes(payload,maximum=65536)
        raw=json.dumps(payload,allow_nan=False)
        if len(raw.encode())>65536:raise ValueError("Payload too large")
        row=OutboxEvent(name=name,payload=raw,delivered=0)
        session.add(row);session.flush()
        return row.id
    @staticmethod
    def _filter(name):
        if name is None:return []
        if not isinstance(name,str) or not 1<=len(name)<=160:raise ValueError("Invalid event filter")
        return [OutboxEvent.name==name]
    def drain(self,limit=100,*,name=None):
        if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
        filters=self._filter(name)
        with self.db.transaction() as s:
            rows=list(s.execute(select(OutboxEvent.id,OutboxEvent.name,OutboxEvent.payload).where(OutboxEvent.delivered==0,*filters).order_by(OutboxEvent.id).limit(limit)))
        done=0
        for identity,event_name,payload in rows:
            sync_call(self.events.dispatch,event_name,decode_strict_json(payload.encode('utf-8'),max_bytes=65536))
            with self.db.transaction() as s:
                done+=s.execute(update(OutboxEvent).where(OutboxEvent.id==identity,OutboxEvent.delivered==0).values(delivered=1)).rowcount
        return done
    def backlog(self,*,name=None):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(OutboxEvent).where(OutboxEvent.delivered==0,*self._filter(name)))
    def prune_delivered(self,*,through,limit=100,confirmed=False,name=None):
        if type(confirmed) is not bool or type(through) is not int or not 0<=through<2**63 or type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid retention policy")
        if not confirmed:raise PermissionError("Explicit confirmation required")
        conditions=[OutboxEvent.delivered==1,OutboxEvent.id<=through,*self._filter(name)]
        with self.db.transaction() as s:
            ids=list(s.scalars(select(OutboxEvent.id).where(*conditions).order_by(OutboxEvent.id).limit(limit)))
            if not ids:return 0
            return s.execute(delete(OutboxEvent).where(OutboxEvent.id.in_(ids),*conditions)).rowcount

def prepare_event(name,payload,*,max_bytes=65536):
    if not isinstance(name,str) or not 1<=len(name)<=160 or any(ord(c)<33 or ord(c)==127 for c in name) or type(max_bytes) is not int or not 1<=max_bytes<=65536:raise ValueError("Invalid event")
    canonical_cache_bytes(payload,maximum=max_bytes)
    raw=json.dumps(payload,allow_nan=False);size=len(raw.encode())
    if size>max_bytes:raise ValueError("Payload exceeds budget")
    return {"name":name,"payload":json.loads(raw),"bytes":size}

def prepare_batch(entries,*,max_jobs=100,max_total=1048576):
    from itertools import islice
    if type(max_jobs) is not int or not 1<=max_jobs<=1000 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid limits")
    rows=[];total=0
    for entry in islice(entries,max_jobs+1):
        if len(rows)>=max_jobs:raise ValueError("Too many events")
        row=prepare_event(*entry);total+=row["bytes"]
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append(row)
    return tuple(rows)

def require_transaction(session):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    return session

def enqueue_checked(outbox,session,name,payload):
    require_transaction(session);row=prepare_event(name,payload)
    return outbox.enqueue(session,row["name"],row["payload"])

def enqueue_batch(outbox,session,entries,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    return tuple(outbox.enqueue(session,r["name"],r["payload"]) for r in rows)

def enqueue_authorized(outbox,session,entries,*,actor,authorize,**limits):
    require_transaction(session);rows=prepare_batch(entries,**limits)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r["name"],deepcopy(r["payload"])) is not True for r in rows):raise PermissionError("Event denied")
    return tuple(outbox.enqueue(session,r["name"],r["payload"]) for r in rows)

def batch_report(entries,**limits):
    from collections import Counter
    rows=prepare_batch(entries,**limits)
    return {"count":len(rows),"bytes":sum(r["bytes"] for r in rows),"events":dict(Counter(r["name"] for r in rows))}

def pending_page(outbox,*,actor,authorize,after=0,limit=100):
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid selection")
    if actor is None or not callable(authorize) or sync_call(authorize,actor,"inventory") is not True:raise PermissionError("Inventory denied")
    with outbox.db.transaction() as s:
        rows=list(s.execute(select(OutboxEvent.id,OutboxEvent.name).where(OutboxEvent.delivered==0,OutboxEvent.id>after).order_by(OutboxEvent.id).limit(limit+1)))
    return {"items":tuple({"id":i,"name":n} for i,n in rows[:limit]),"next_cursor":rows[limit-1][0] if len(rows)>limit else None}

def inventory_report(page):
    from collections import Counter
    return {"count":len(page["items"]),"events":dict(Counter(r["name"] for r in page["items"])),"complete":page["next_cursor"] is None}

def drain_authorized(outbox,*,actor,authorize,limit=100,confirmed=False):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    if confirmed is not True or actor is None or not callable(authorize) or sync_call(authorize,actor,"drain") is not True:raise PermissionError("Drain denied")
    return outbox.drain(limit=limit)

def outbox_consumer_registry(handlers):
    if not isinstance(handlers,dict) or not 1<=len(handlers)<=1000 or any(not callable(v) for v in handlers.values()):raise ValueError("Invalid handlers")
    for name in handlers:prepare_event(name,None)
    return dict(handlers)

def outbox_consumer_select(session,handlers,*,limit=100):
    handlers=outbox_consumer_registry(handlers)
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    require_transaction(session)
    rows=session.execute(select(OutboxEvent.id,OutboxEvent.name).where(OutboxEvent.delivered==0,OutboxEvent.name.in_(handlers)).order_by(OutboxEvent.id).limit(limit)).all()
    return tuple({"id":i,"name":name} for i,name in rows)

def outbox_consumer_claim(session,identity,name):
    if type(identity) is not int or identity<1:raise ValueError("Invalid identity")
    prepare_event(name,None);require_transaction(session)
    return session.execute(update(OutboxEvent).where(OutboxEvent.id==identity,OutboxEvent.name==name,OutboxEvent.delivered==0).values(delivered=1).returning(OutboxEvent.payload)).scalar_one_or_none()

def outbox_consumer_process(session,identity,name,handler):
    from .orm_tools import sync_call
    if not callable(handler):raise TypeError("Expected handler")
    require_transaction(session)
    with savepoint(session):
        raw=outbox_consumer_claim(session,identity,name)
        if raw is None:return False
        # Handler must perform its database work in this same transaction.
        sync_call(handler,session,identity,decode_strict_json(raw.encode('utf-8'),max_bytes=65536))
        session.flush()
        return True

def outbox_consumer_batch(session,handlers,*,limit=100):
    handlers=outbox_consumer_registry(handlers)
    rows=outbox_consumer_select(session,handlers,limit=limit)
    return tuple(row["id"] for row in rows if outbox_consumer_process(session,row["id"],row["name"],handlers[row["name"]]))

def outbox_consumer_transaction(db,handlers,*,limit=100):
    with db.transaction() as s:return outbox_consumer_batch(s,handlers,limit=limit)

def outbox_consumer_authorized(db,handlers,*,actor,authorize,limit=100):
    from .orm_tools import sync_call
    handlers=outbox_consumer_registry(handlers)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in handlers):raise PermissionError("Outbox consumption denied")
    return outbox_consumer_transaction(db,handlers,limit=limit)

def outbox_consumer_backlog(db,handlers):
    handlers=outbox_consumer_registry(handlers)
    with db.transaction() as s:
        rows=dict(s.execute(select(OutboxEvent.name,func.count()).where(OutboxEvent.delivered==0,OutboxEvent.name.in_(handlers)).group_by(OutboxEvent.name)).all())
    return {k:rows.get(k,0) for k in handlers}

def outbox_consumer_require_empty(db,handlers):
    report=outbox_consumer_backlog(db,handlers)
    if any(report.values()):raise RuntimeError("Outbox backlog remains")
    return report

def outbox_consumer_service(db,handlers,*,limit=100):
    handlers=outbox_consumer_registry(handlers)
    return lambda:outbox_consumer_transaction(db,handlers,limit=limit)


def outbox_manifest(entries,**limits):
    import hashlib
    rows=prepare_batch(entries,**limits)
    return tuple({'name':v['name'],'bytes':v['bytes'],'digest':hashlib.sha256(json.dumps(v['payload'],sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()} for v in rows)

def outbox_manifest_digest(entries,**limits):
    import hashlib
    return hashlib.sha256(json.dumps(outbox_manifest(entries,**limits),sort_keys=True).encode()).hexdigest()

def outbox_manifest_verify(entries,digest,**limits):
    import hmac
    rows=prepare_batch(entries,**limits);items=tuple((v['name'],v['payload']) for v in rows)
    if not isinstance(digest,str) or not hmac.compare_digest(outbox_manifest_digest(items,**limits),digest):raise ValueError('Manifest mismatch')
    return items

def outbox_name_budgets(entries,limits,**options):
    from collections import Counter
    rows=prepare_batch(entries,**options);counts=Counter(v['name'] for v in rows)
    if not isinstance(limits,dict) or not counts.keys()<=limits.keys() or any(type(v) is not int or v<0 for v in limits.values()) or any(n>limits[k] for k,n in counts.items()):raise ValueError('Event count budget exceeded')
    return tuple((v['name'],v['payload']) for v in rows)

def outbox_byte_budgets(entries,limits,**options):
    rows=prepare_batch(entries,**options);counts={}
    for v in rows:counts[v['name']]=counts.get(v['name'],0)+v['bytes']
    if not isinstance(limits,dict) or not counts.keys()<=limits.keys() or any(type(v) is not int or v<0 for v in limits.values()) or any(n>limits[k] for k,n in counts.items()):raise ValueError('Event byte budget exceeded')
    return tuple((v['name'],v['payload']) for v in rows)

def outbox_enqueue_manifest(outbox,session,entries,digest,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    require_transaction(session);items=outbox_manifest_verify(entries,digest,**limits)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k,deepcopy(v)) is not True for k,v in items):raise PermissionError('Event denied')
    return enqueue_batch(outbox,session,items,**limits)

def outbox_manifest_checkpoint(entries,**limits):
    rows=prepare_batch(entries,**limits);items=tuple((v['name'],v['payload']) for v in rows)
    return {'entries':items,'digest':outbox_manifest_digest(items,**limits)}

def outbox_manifest_restore(document,**limits):
    if not isinstance(document,dict) or set(document)!={'entries','digest'}:raise ValueError('Invalid manifest checkpoint')
    return outbox_manifest_verify(document['entries'],document['digest'],**limits)

def outbox_manifest_enqueue_checkpoint(outbox,session,document,*,actor,authorize,**limits):
    items=outbox_manifest_restore(document,**limits)
    return outbox_enqueue_manifest(outbox,session,items,document['digest'],actor=actor,authorize=authorize,**limits)

def outbox_manifest_report(entries,**limits):
    rows=prepare_batch(entries,**limits);items=tuple((v['name'],v['payload']) for v in rows)
    return {**batch_report(items,**limits),'digest':outbox_manifest_digest(items,**limits)}
