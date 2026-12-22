from dataclasses import dataclass

@dataclass(frozen=True)
class ConsumerCheckpoint:
    consumer: str
    offset: int = 0
    def __post_init__(self):
        if not isinstance(self.consumer,str) or not self.consumer or len(self.consumer)>128 or type(self.offset) is not int or self.offset<0:
            raise ValueError("Invalid checkpoint")
    def advance(self, offset):
        if type(offset) is not int or offset<self.offset:
            raise ValueError("Checkpoint cannot move backward")
        return ConsumerCheckpoint(self.consumer,offset)
    def includes(self, offset):
        if type(offset) is not int or offset<1: raise ValueError("Invalid event offset")
        return offset<=self.offset

    def acknowledge(self,offset):
        if type(offset) is not int or offset<1:raise ValueError("Invalid event offset")
        if offset<=self.offset:return self
        if offset!=self.offset+1:raise ValueError("Event offset gap")
        return self.advance(offset)

    def as_dict(self):
        return {"consumer":self.consumer,"offset":self.offset}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={"consumer","offset"}:raise ValueError("Invalid checkpoint document")
        return cls(**value)

    def next_offset(self):
        return self.offset+1

    def acknowledge_many(self,offsets):
        if not isinstance(offsets,(list,tuple)) or len(offsets)>10000: raise ValueError('Invalid offset batch')
        result=self
        for offset in offsets: result=result.acknowledge(offset)
        return result

    def pending_offsets(self,through,*,limit=1000):
        if type(through) is not int or through<0 or type(limit) is not int or not 1<=limit<=10000: raise ValueError('Invalid range')
        return tuple(range(self.offset+1,min(through,self.offset+limit)+1))

    def lag(self,latest):
        if type(latest) is not int or latest<self.offset: raise ValueError('Invalid latest offset')
        return latest-self.offset

    def caught_up(self,latest):
        return self.lag(latest)==0

    def merge(self,other):
        if not isinstance(other,ConsumerCheckpoint) or other.consumer!=self.consumer: raise ValueError('Different consumer')
        return self.advance(max(self.offset,other.offset))

    def compare(self,other):
        if not isinstance(other,ConsumerCheckpoint) or other.consumer!=self.consumer: raise ValueError('Different consumer')
        return (self.offset>other.offset)-(self.offset<other.offset)

    def acknowledge_range(self,first,last):
        if type(first) is not int or type(last) is not int or not 1<=first<=last or first>self.offset+1: raise ValueError('Invalid offset range')
        return self.advance(max(self.offset,last))

    def to_json(self):
        import json
        return json.dumps(self.as_dict(),separators=(',',':'))

    @classmethod
    def from_json(cls,raw):
        from .json_serialization import load_object
        return cls.from_dict(load_object(raw,max_bytes=4096))


def checkpoint_inventory(checkpoints,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid maximum')
    rows=tuple(islice(checkpoints,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,ConsumerCheckpoint) for v in rows) or len({v.consumer for v in rows})!=len(rows): raise ValueError('Invalid checkpoints')
    return {v.consumer:v for v in rows}


def checkpoint_lag_report(checkpoints,latest):
    return {k:v.lag(latest) for k,v in checkpoint_inventory(checkpoints).items()}


def checkpoint_low_watermark(checkpoints):
    rows=checkpoint_inventory(checkpoints)
    return min((v.offset for v in rows.values()),default=None)


def checkpoint_high_watermark(checkpoints):
    rows=checkpoint_inventory(checkpoints)
    return max((v.offset for v in rows.values()),default=None)


def checkpoint_pending(checkpoint,events,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid event budget')
    rows=tuple(islice(events,maximum+1))
    if len(rows)>maximum or any(type(k) is not int or k<1 for k,v in rows) or any(a[0]>=b[0] for a,b in zip(rows,rows[1:])): raise ValueError('Invalid event inventory')
    result=tuple((k,v) for k,v in rows if not checkpoint.includes(k))
    checkpoint.acknowledge_many([k for k,v in result])
    return result


def consume_checkpointed(checkpoint,events,handler,save,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(save): raise TypeError('Expected callbacks')
    for offset,payload in checkpoint_pending(checkpoint,events,maximum=maximum):
        sync_call(handler,payload);next_checkpoint=checkpoint.acknowledge(offset);sync_call(save,next_checkpoint);checkpoint=next_checkpoint
    return checkpoint


def checkpoint_plan(checkpoint,events,*,maximum=1000):
    rows=checkpoint_pending(checkpoint,events,maximum=maximum)
    return {'count':len(rows),'next':rows[0][0] if rows else None,'through':rows[-1][0] if rows else checkpoint.offset}


def checkpoint_documents(checkpoints):
    return tuple(v.as_dict() for v in checkpoint_inventory(checkpoints).values())


def checkpoint_from_documents(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>1000: raise ValueError('Invalid document inventory')
    return checkpoint_inventory(ConsumerCheckpoint.from_dict(v) for v in rows)


def checkpoint_merge_fleet(previous,current):
    a,b=map(checkpoint_inventory,(previous,current))
    return {**a,**{k:a[k].merge(v) if k in a else v for k,v in b.items()}}

def checkpoint_require_offset(checkpoint,offset):
    if not isinstance(checkpoint,ConsumerCheckpoint) or type(offset) is not int or offset!=checkpoint.next_offset(): raise ValueError("Expected next offset")
    return offset

def checkpoint_fleet_changes(previous,current):
    a,b=map(checkpoint_inventory,(previous,current))
    if any(b[k].offset<a[k].offset for k in a.keys()&b.keys()): raise ValueError("Checkpoint regression")
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"advanced":{k:b[k].offset-a[k].offset for k in a if k in b and b[k].offset>a[k].offset}}

def checkpoint_lagging(checkpoints,latest,*,threshold=1):
    if type(threshold) is not int or threshold<1: raise ValueError("Invalid threshold")
    return tuple(k for k,v in checkpoint_lag_report(checkpoints,latest).items() if v>=threshold)

def checkpoint_fleet_ready(checkpoints,latest):
    rows=checkpoint_lag_report(checkpoints,latest)
    return bool(rows) and all(v==0 for v in rows.values())

def checkpoint_retention_floor(checkpoints,*,keep=0):
    if type(keep) is not int or keep<0: raise ValueError("Invalid retention")
    low=checkpoint_low_watermark(checkpoints)
    return max(0,low-keep) if low is not None else None

def checkpoint_next_batch(checkpoint,events,*,size=100,maximum=1000):
    if type(size) is not int or not 1<=size<=maximum: raise ValueError("Invalid batch size")
    return checkpoint_pending(checkpoint,events,maximum=maximum)[:size]

def consume_checkpointed_transaction(db,checkpoint,events,handler,save,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(save): raise TypeError("Expected callbacks")
    rows=checkpoint_pending(checkpoint,events,maximum=maximum)
    if not rows: return checkpoint
    with db.transaction() as session:
        for offset,payload in rows:
            sync_call(handler,session,payload)
            checkpoint=checkpoint.acknowledge(offset)
            sync_call(save,session,checkpoint)
    return checkpoint

def checkpoint_fleet_report(checkpoints,latest):
    rows=checkpoint_inventory(checkpoints)
    lag=checkpoint_lag_report(rows.values(),latest)
    return {"consumers":len(rows),"total_lag":sum(lag.values()),"maximum_lag":max(lag.values(),default=None),"ready":bool(rows) and not any(lag.values())}

def checkpoint_require_consumers(checkpoints,required):
    rows=checkpoint_inventory(checkpoints)
    if not isinstance(required,(list,tuple)) or len(required)>1000 or any(k not in rows for k in required): raise ValueError("Missing consumer")
    return {k:rows[k] for k in required}

def checkpoint_fleet_select(checkpoints,consumers):
    rows=checkpoint_inventory(checkpoints)
    if not isinstance(consumers,(list,tuple)) or len(consumers)>1000: raise ValueError("Invalid consumer selection")
    return tuple(rows[k] for k in dict.fromkeys(consumers) if k in rows)

from sqlalchemy import String,BigInteger,update,delete
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model

class ConsumerCheckpointRow(Model):
    __tablename__="pyweb_event_consumer_offsets"
    consumer:Mapped[str]=mapped_column(String(128),primary_key=True)
    offset:Mapped[int]=mapped_column(BigInteger)

class PersistentCheckpoints:
    def __init__(self,db):self.db=db

    def create(self,consumer,offset=0):
        row=ConsumerCheckpoint(consumer,offset)
        if offset>=2**63:raise ValueError("Offset too large")
        with self.db.transaction() as s:s.add(ConsumerCheckpointRow(**row.as_dict()))
        return row

    def load(self,consumer):
        ConsumerCheckpoint(consumer)
        with self.db.transaction() as s:
            row=s.get(ConsumerCheckpointRow,consumer)
            return None if row is None else ConsumerCheckpoint(row.consumer,row.offset)

    def require(self,consumer):
        row=self.load(consumer)
        if row is None:raise LookupError("Checkpoint unavailable")
        return row

    def compare_and_set(self,expected,target):
        if not isinstance(expected,ConsumerCheckpoint) or not isinstance(target,ConsumerCheckpoint) or expected.consumer!=target.consumer or not expected.offset<=target.offset<2**63:raise ValueError("Invalid checkpoint transition")
        with self.db.transaction() as s:
            return s.execute(update(ConsumerCheckpointRow).where(ConsumerCheckpointRow.consumer==expected.consumer,ConsumerCheckpointRow.offset==expected.offset).values(offset=target.offset)).rowcount==1

    def acknowledge(self,consumer,offset):
        row=self.require(consumer);target=row.acknowledge(offset)
        if target!=row and not self.compare_and_set(row,target):raise RuntimeError("Checkpoint conflict")
        return target

    def acknowledge_batch(self,consumer,offsets):
        row=self.require(consumer);target=row.acknowledge_many(offsets)
        if target!=row and not self.compare_and_set(row,target):raise RuntimeError("Checkpoint conflict")
        return target

    def consume_transaction(self,consumer,events,handler,*,maximum=1000):
        from .orm_tools import sync_call
        if not callable(handler):raise TypeError("Expected handler")
        row=self.require(consumer);pending=checkpoint_pending(row,events,maximum=maximum)
        target=row.acknowledge_many([k for k,_ in pending])
        if target.offset>=2**63:raise ValueError("Offset too large")
        with self.db.transaction() as s:
            changed=s.execute(update(ConsumerCheckpointRow).where(ConsumerCheckpointRow.consumer==consumer,ConsumerCheckpointRow.offset==row.offset).values(offset=target.offset)).rowcount
            if changed!=1:raise RuntimeError("Checkpoint conflict")
            for offset,payload in pending:sync_call(handler,s,offset,payload)
        return target

    def lag(self,consumer,latest):
        return self.require(consumer).lag(latest)

    def remove(self,expected):
        if not isinstance(expected,ConsumerCheckpoint):raise TypeError("Expected checkpoint")
        with self.db.transaction() as s:
            return s.execute(delete(ConsumerCheckpointRow).where(ConsumerCheckpointRow.consumer==expected.consumer,ConsumerCheckpointRow.offset==expected.offset)).rowcount==1

    def authorized_load(self,consumer,*,actor,authorize):
        from .orm_tools import sync_call
        if actor is None or not callable(authorize) or sync_call(authorize,actor,consumer) is not True:raise PermissionError("Checkpoint denied")
        return self.load(consumer)

def checkpoint_lag_policy(limits):
    if not isinstance(limits,dict) or not 1<=len(limits)<=1000 or any(not isinstance(k,str) or not k or type(v) is not int or v<0 for k,v in limits.items()):raise ValueError('Invalid lag policy')
    return dict(limits)

def checkpoint_lag_violations(checkpoints,latest,limits):
    limits=checkpoint_lag_policy(limits);rows=checkpoint_lag_report(checkpoints,latest)
    if rows.keys()!=limits.keys():raise ValueError('Consumer inventory mismatch')
    return {k:rows[k]-limits[k] for k in rows if rows[k]>limits[k]}

def checkpoint_require_lag_budget(checkpoints,latest,limits):
    rows=checkpoint_inventory(checkpoints)
    if checkpoint_lag_violations(rows.values(),latest,limits):raise RuntimeError('Consumer lag exceeded')
    return rows

def checkpoint_lag_budget_report(checkpoints,latest,limits):
    rows=checkpoint_inventory(checkpoints);violations=checkpoint_lag_violations(rows.values(),latest,limits)
    return {'ready':not violations,'violations':violations,'lag':checkpoint_lag_report(rows.values(),latest)}

def checkpoint_lag_priority(checkpoints,latest):
    rows=checkpoint_lag_report(checkpoints,latest)
    return tuple(sorted(rows,key=lambda k:(-rows[k],k)))

def checkpoint_retention_safe(checkpoints,through,*,keep=0):
    if type(through) is not int or through<0:raise ValueError('Invalid retention offset')
    floor=checkpoint_retention_floor(checkpoints,keep=keep)
    return floor is not None and through<=floor

def checkpoint_require_retention(checkpoints,through,*,keep=0):
    if not checkpoint_retention_safe(checkpoints,through,keep=keep):raise RuntimeError('Retention would remove pending events')
    return through

def checkpoint_inventory_digest(checkpoints):
    import hashlib,json
    rows=checkpoint_inventory(checkpoints)
    return hashlib.sha256(json.dumps([rows[k].as_dict() for k in sorted(rows)],sort_keys=True).encode()).hexdigest()

def checkpoint_inventory_verify(checkpoints,digest):
    import hmac
    rows=checkpoint_inventory(checkpoints)
    if not isinstance(digest,str) or not hmac.compare_digest(checkpoint_inventory_digest(rows.values()),digest):raise ValueError('Checkpoint mismatch')
    return rows

def checkpoint_require_progress(before,after):
    a,b=map(checkpoint_inventory,(before,after))
    if a.keys()!=b.keys():raise ValueError('Consumer inventory changed')
    report=checkpoint_fleet_changes(a.values(),b.values())
    return report['advanced']


def checkpoint_cas_expected(checkpoint,offset):
    checkpoint_require_offset(checkpoint,offset)
    return checkpoint.as_dict(),checkpoint.acknowledge(offset).as_dict()

def checkpoint_cas_advance(checkpoint,offset,save):
    from .orm_tools import sync_call
    old,new=checkpoint_cas_expected(checkpoint,offset)
    if sync_call(save,old,new) is not True:raise RuntimeError("Checkpoint conflict")
    return ConsumerCheckpoint.from_dict(new)

def checkpoint_cas_consume(db,checkpoint,events,handler,save,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(save):raise TypeError("Expected callbacks")
    rows=checkpoint_pending(checkpoint,events,maximum=maximum)
    with db.transaction() as session:
        for offset,payload in rows:
            sync_call(handler,session,payload)
            checkpoint=checkpoint_cas_advance(checkpoint,offset,lambda old,new:sync_call(save,session,old,new))
    return checkpoint

def checkpoint_cas_reconcile(checkpoint,load):
    from .orm_tools import sync_call
    current=sync_call(load,checkpoint.consumer)
    if not isinstance(current,ConsumerCheckpoint) or current.consumer!=checkpoint.consumer or current.offset<checkpoint.offset:raise RuntimeError("Invalid checkpoint state")
    return current

def checkpoint_cas_resume(db,checkpoint,events,handler,save,load,**options):
    current=checkpoint_cas_reconcile(checkpoint,load)
    return checkpoint_cas_consume(db,current,events,handler,save,**options)

def checkpoint_cas_lag_limit(checkpoint,latest,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid lag limit")
    lag=checkpoint.lag(latest)
    if lag>maximum:raise RuntimeError("Consumer lag exceeds limit")
    return lag

def checkpoint_cas_batch_report(previous,current):
    if previous.consumer!=current.consumer or current.offset<previous.offset:raise ValueError("Invalid progress")
    return {"consumer":current.consumer,"start":previous.offset,"end":current.offset,"processed":current.offset-previous.offset}

def checkpoint_cas_retry_window(checkpoint,events,*,size=100,maximum=1000):
    rows=checkpoint_next_batch(checkpoint,events,size=size,maximum=maximum)
    return {"events":rows,"expected":checkpoint.as_dict(),"target":checkpoint.acknowledge_many([k for k,_ in rows]).as_dict()}

def checkpoint_cas_authorized(db,checkpoint,events,handler,save,*,actor,authorize,maximum=1000):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,checkpoint.consumer) is not True:raise PermissionError("Consumer denied")
    return checkpoint_cas_consume(db,checkpoint,events,handler,save,maximum=maximum)

def checkpoint_cas_service(db,handler,save):
    if not callable(handler) or not callable(save):raise TypeError("Expected callbacks")
    return lambda checkpoint,events:checkpoint_cas_consume(db,checkpoint,events,handler,save)
