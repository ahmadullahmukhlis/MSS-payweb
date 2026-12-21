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
