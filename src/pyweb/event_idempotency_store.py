from collections import OrderedDict
from threading import Lock

class EventIdempotencyStore:
    """Bounded process-local record of successfully processed event IDs."""
    def __init__(self,capacity=10000):
        if type(capacity) is not int or not 1<=capacity<=1000000: raise ValueError("Invalid capacity")
        self._capacity=capacity
        self._entries=OrderedDict()
        self._lock=Lock()
    @staticmethod
    def _key(consumer,event_id):
        if any(not isinstance(v,str) or not v or len(v)>256 for v in (consumer,event_id)): raise ValueError("Invalid identity")
        return consumer,event_id
    def contains(self,consumer,event_id):
        key=self._key(consumer,event_id)
        with self._lock: return key in self._entries
    def record(self,consumer,event_id):
        key=self._key(consumer,event_id)
        with self._lock:
            if key in self._entries: return False
            self._entries[key]=None
            if len(self._entries)>self._capacity: self._entries.popitem(last=False)
            return True
    def forget(self,consumer,event_id):
        key=self._key(consumer,event_id)
        with self._lock:
            if key not in self._entries: return False
            del self._entries[key]
            return True
    def __len__(self):
        with self._lock: return len(self._entries)

    def contains_many(self,consumer,event_ids):
        if not isinstance(event_ids,(tuple,list)) or len(event_ids)>1000: raise ValueError('Invalid event selection')
        keys=tuple(self._key(consumer,i) for i in event_ids)
        with self._lock: return {i:key in self._entries for i,key in zip(event_ids,keys)}

    def record_many(self,consumer,event_ids):
        if not isinstance(event_ids,(tuple,list)) or not 1<=len(event_ids)<=1000: raise ValueError('Invalid event selection')
        keys=tuple(self._key(consumer,i) for i in event_ids)
        if len(set(keys))!=len(keys): raise ValueError('Duplicate event')
        with self._lock:
            added=[]
            for key in keys:
                if key not in self._entries: self._entries[key]=None;added.append(key[1])
            while len(self._entries)>self._capacity: self._entries.popitem(last=False)
            return tuple(added)

    def forget_many(self,consumer,event_ids):
        if not isinstance(event_ids,(tuple,list)) or len(event_ids)>1000: raise ValueError('Invalid event selection')
        keys=tuple(dict.fromkeys(self._key(consumer,i) for i in event_ids))
        with self._lock:
            found=[key for key in keys if key in self._entries]
            for key in found: del self._entries[key]
            return len(found)

    def consumer_ids(self,consumer,*,limit=1000):
        self._key(consumer,'validation')
        if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
        from itertools import islice
        with self._lock: return tuple(islice((i for c,i in self._entries if c==consumer),limit))

    def consumer_count(self,consumer):
        self._key(consumer,'validation')
        with self._lock: return sum(c==consumer for c,_ in self._entries)

    def forget_consumer(self,consumer):
        self._key(consumer,'validation')
        with self._lock:
            keys=[key for key in self._entries if key[0]==consumer]
            for key in keys: del self._entries[key]
            return len(keys)

    def clear(self):
        with self._lock:
            count=len(self._entries);self._entries.clear();return count

    def remaining(self):
        with self._lock: return self._capacity-len(self._entries)

    def resize(self,capacity):
        if type(capacity) is not int or not 1<=capacity<=1000000: raise ValueError('Invalid capacity')
        with self._lock:
            self._capacity=capacity;removed=[]
            while len(self._entries)>capacity: removed.append(self._entries.popitem(last=False)[0])
            return tuple(removed)

    def missing(self,consumer,event_ids):
        return tuple(i for i,present in self.contains_many(consumer,event_ids).items() if not present)

    def capacity(self):
        with self._lock: return self._capacity

    def consumers(self):
        with self._lock: return tuple(dict.fromkeys(c for c,_ in self._entries))

    def checkpoint(self):
        with self._lock: return {"capacity":self._capacity,"entries":[list(k) for k in self._entries]}

    @classmethod
    def from_checkpoint(cls,document):
        if not isinstance(document,dict) or set(document)!={"capacity","entries"} or not isinstance(document["entries"],list): raise ValueError("Invalid checkpoint")
        store=cls(document["capacity"])
        if len(document["entries"])>store._capacity: raise ValueError("Checkpoint exceeds capacity")
        keys=[]
        for row in document["entries"]:
            if not isinstance(row,(list,tuple)) or len(row)!=2: raise ValueError("Invalid checkpoint entry")
            keys.append(cls._key(*row))
        if len(set(keys))!=len(keys): raise ValueError("Duplicate checkpoint entry")
        store._entries.update((key,None) for key in keys)
        return store

    def restore(self,document):
        replacement=self.from_checkpoint(document)
        with self._lock:
            if replacement._capacity!=self._capacity: raise ValueError("Capacity mismatch")
            self._entries=replacement._entries
        return self

    def clone(self):
        return self.from_checkpoint(self.checkpoint())

    def consumer_report(self):
        from collections import Counter
        with self._lock: return dict(Counter(c for c,_ in self._entries))

    def oldest(self):
        with self._lock: return next(iter(self._entries),None)

    def newest(self):
        with self._lock: return next(reversed(self._entries),None)

    def merge_checkpoint(self,document):
        replacement=self.from_checkpoint(document)
        with self._lock:
            incoming=tuple(k for k in replacement._entries if k not in self._entries)
            if len(self._entries)+len(incoming)>self._capacity: raise ValueError("Merge exceeds capacity")
            self._entries.update((k,None) for k in incoming)
            return len(incoming)

from sqlalchemy import String,BigInteger,select,delete
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import IntegrityError
from .database import Model

class EventReceipt(Model):
    __tablename__="pyweb_event_receipts"
    consumer:Mapped[str]=mapped_column(String(256),primary_key=True)
    event_id:Mapped[str]=mapped_column(String(256),primary_key=True)
    created:Mapped[int]=mapped_column(BigInteger)

class SQLEventReceipts:
    def __init__(self,db):self.db=db

    def contains(self,consumer,event_id):
        key=EventIdempotencyStore._key(consumer,event_id)
        with self.db.transaction() as s:return s.get(EventReceipt,key) is not None

    def claim(self,session,consumer,event_id,created):
        consumer,event_id=EventIdempotencyStore._key(consumer,event_id)
        if type(created) is not int or not 0<=created<2**63 or not session.in_transaction():raise ValueError("Invalid receipt transaction")
        try:
            with session.begin_nested():
                session.add(EventReceipt(consumer=consumer,event_id=event_id,created=created))
                session.flush()
        except IntegrityError:
            if session.get(EventReceipt,(consumer,event_id)) is None:raise
            return False
        return True

    def process(self,consumer,event_id,handler,*,created):
        from .orm_tools import sync_call
        with self.db.transaction() as s:
            if not self.claim(s,consumer,event_id,created):return {"processed":False}
            return {"processed":True,"result":sync_call(handler,s)}

    def record(self,consumer,event_id,*,created):
        with self.db.transaction() as s:return self.claim(s,consumer,event_id,created)

    def lookup(self,consumer,event_id):
        key=EventIdempotencyStore._key(consumer,event_id)
        with self.db.transaction() as s:
            row=s.get(EventReceipt,key)
            return None if row is None else {"consumer":row.consumer,"event_id":row.event_id,"created":row.created}

    def inventory(self,consumer,*,after="",limit=100):
        EventIdempotencyStore._key(consumer,"validation")
        if not isinstance(after,str) or len(after)>256 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid page")
        with self.db.transaction() as s:
            rows=s.execute(select(EventReceipt.event_id,EventReceipt.created).where(EventReceipt.consumer==consumer,EventReceipt.event_id>after).order_by(EventReceipt.event_id).limit(limit+1)).all()
        return {"items":tuple({"event_id":i,"created":t} for i,t in rows[:limit]),"next":rows[limit-1][0] if len(rows)>limit else None}

    def forget(self,consumer,event_id,*,expected_created):
        EventIdempotencyStore._key(consumer,event_id)
        if type(expected_created) is not int or expected_created<0:raise ValueError("Invalid receipt version")
        with self.db.transaction() as s:
            return s.execute(delete(EventReceipt).where(EventReceipt.consumer==consumer,EventReceipt.event_id==event_id,EventReceipt.created==expected_created)).rowcount==1

    def prune(self,consumer,*,before,limit=100):
        EventIdempotencyStore._key(consumer,"validation")
        if type(before) is not int or before<0 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid retention")
        condition=(EventReceipt.consumer==consumer,EventReceipt.created<before)
        with self.db.transaction() as s:
            ids=tuple(s.scalars(select(EventReceipt.event_id).where(*condition).order_by(EventReceipt.created,EventReceipt.event_id).limit(limit)))
            return s.execute(delete(EventReceipt).where(*condition,EventReceipt.event_id.in_(ids))).rowcount if ids else 0

    def authorized_inventory(self,consumer,*,actor,authorize,**options):
        from .orm_tools import sync_call
        if actor is None or not callable(authorize) or sync_call(authorize,actor,consumer) is not True:raise PermissionError("Inventory denied")
        return self.inventory(consumer,**options)

    def process_batch(self,consumer,events,handler,*,created,maximum=100):
        from itertools import islice
        from .orm_tools import sync_call
        if type(maximum) is not int or not 1<=maximum<=500 or not callable(handler):raise ValueError("Invalid batch")
        rows=tuple(islice(events,maximum+1))
        if len(rows)>maximum:raise ValueError("Batch exceeded")
        keys=[EventIdempotencyStore._key(consumer,i) for i,_ in rows]
        if len(set(keys))!=len(keys):raise ValueError("Duplicate event")
        with self.db.transaction() as s:
            return tuple(i for i,payload in rows if self.claim(s,consumer,i,created) and (sync_call(handler,s,payload),True)[1])

def receipt_checkpoint_digest(document):
    import hashlib,json
    row=EventIdempotencyStore.from_checkpoint(document).checkpoint()
    return hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()

def receipt_checkpoint_verify(document,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(receipt_checkpoint_digest(document),digest):raise ValueError('Receipt checkpoint mismatch')
    return EventIdempotencyStore.from_checkpoint(document)

def receipt_checkpoint_changes(before,after):
    a,b=[tuple(map(tuple,EventIdempotencyStore.from_checkpoint(v).checkpoint()['entries'])) for v in (before,after)]
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b)}

def receipt_checkpoint_require_retained(before,after):
    row=receipt_checkpoint_changes(before,after)
    if row['removed']:raise ValueError('Receipt retention lost')
    return row

def receipt_checkpoint_consumer_select(document,consumer):
    s=EventIdempotencyStore.from_checkpoint(document);s._key(consumer,'validation')
    return {'capacity':s.capacity(),'entries':[r for r in s.checkpoint()['entries'] if r[0]==consumer]}

def receipt_checkpoint_report(document):
    s=EventIdempotencyStore.from_checkpoint(document)
    return {'count':len(s),'remaining':s.remaining(),'consumers':s.consumer_report()}

def receipt_checkpoint_require_capacity(document,count):
    s=EventIdempotencyStore.from_checkpoint(document)
    if type(count) is not int or count<0 or count>s.remaining():raise ValueError('Receipt capacity exceeded')
    return s

def receipt_checkpoint_merge_verified(store,document,digest):
    receipt_checkpoint_verify(document,digest)
    return store.merge_checkpoint(document)

def receipt_checkpoint_restore_verified(store,document,digest):
    receipt_checkpoint_verify(document,digest)
    return store.restore(document)

def receipt_checkpoint_consumer_budget(document,limits):
    rows=receipt_checkpoint_report(document)['consumers']
    if not isinstance(limits,dict) or any(type(v) is not int or v<0 for v in limits.values()) or not rows.keys()<=limits.keys():raise ValueError('Invalid consumer limits')
    if any(v>limits[k] for k,v in rows.items()):raise ValueError('Consumer budget exceeded')
    return {k:limits[k]-rows.get(k,0) for k in limits}


def receipt_batch_entries(consumer,entries,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid receipt budget")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Too many receipts")
    result={}
    for identity,created in rows:
        EventIdempotencyStore._key(consumer,identity)
        if identity in result or type(created) is not int or not 0<=created<2**63:raise ValueError("Invalid receipt")
        result[identity]=created
    return result

def receipt_batch_process(store,consumer,entries,handler,*,maximum=100):
    from .orm_tools import sync_call
    rows=receipt_batch_entries(consumer,entries,maximum=maximum)
    if not callable(handler):raise TypeError("Expected handler")
    with store.db.transaction() as session:
        return {identity:{"processed":True,"result":sync_call(handler,session,identity)} if store.claim(session,consumer,identity,created) else {"processed":False} for identity,created in rows.items()}

def receipt_batch_authorized(store,consumer,entries,handler,*,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    rows=receipt_batch_entries(consumer,entries,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,consumer,k) is not True for k in rows):raise PermissionError("Receipt denied")
    return receipt_batch_process(store,consumer,rows.items(),handler,maximum=maximum)

def receipt_batch_report(results):
    if not isinstance(results,dict) or any(type(v.get("processed")) is not bool for v in results.values()):raise ValueError("Invalid results")
    return {"processed":tuple(k for k,v in results.items() if v["processed"]),"duplicates":tuple(k for k,v in results.items() if not v["processed"])}

def receipt_batch_lookup(store,consumer,entries):
    rows=receipt_batch_entries(consumer,entries)
    with store.db.transaction() as s:
        result=s.execute(select(EventReceipt.event_id,EventReceipt.created).where(EventReceipt.consumer==consumer,EventReceipt.event_id.in_(rows))).all()
        return dict(result)

def receipt_batch_verify(store,consumer,entries):
    rows=receipt_batch_entries(consumer,entries);actual=receipt_batch_lookup(store,consumer,rows.items())
    return {"missing":tuple(k for k in rows if k not in actual),"changed":tuple(k for k in rows if k in actual and rows[k]!=actual[k])}

def receipt_batch_require(store,consumer,entries):
    report=receipt_batch_verify(store,consumer,entries)
    if any(report.values()):raise RuntimeError("Receipt inventory incomplete")
    return report

def receipt_batch_digest(consumer,entries):
    import hashlib,json
    rows=receipt_batch_entries(consumer,entries)
    return hashlib.sha256(json.dumps([consumer,rows],sort_keys=True,separators=(",",":")).encode()).hexdigest()

def receipt_batch_confirm(consumer,entries,expected):
    import hmac
    rows=receipt_batch_entries(consumer,entries)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(receipt_batch_digest(consumer,rows.items()),expected):raise ValueError("Receipt inventory changed")
    return rows

def receipt_batch_service(store,consumer,handler):
    EventIdempotencyStore._key(consumer,"validation")
    if not callable(handler):raise TypeError("Expected handler")
    return lambda entries:receipt_batch_process(store,consumer,entries,handler)
