import json
from dataclasses import dataclass
from datetime import datetime,timezone
from uuid import uuid4
@dataclass(frozen=True)
class EventEnvelope:
    event_id:str
    name:str
    occurred_at:str
    payload_json:str
    @classmethod
    def build(cls,name,payload,*,now=None,maximum=65536):
        if not isinstance(name,str) or not name or len(name)>128 or not isinstance(payload,dict) or type(maximum) is not int or maximum<1: raise ValueError("Invalid event")
        now=now or datetime.now(timezone.utc)
        if now.utcoffset() is None: raise ValueError("Timezone required")
        encoded=json.dumps(payload,allow_nan=False,ensure_ascii=False,separators=(",",":"))
        if len(encoded.encode())>maximum: raise ValueError("Payload too large")
        return cls(uuid4().hex,name,now.astimezone(timezone.utc).isoformat(),encoded)
    def payload(self): return json.loads(self.payload_json)
    def as_dict(self): return {"id":self.event_id,"name":self.name,"occurred_at":self.occurred_at,"payload":self.payload()}

    def validate(self,*,maximum=65536):
        import re
        from .json_serialization import load_object
        if not isinstance(self.event_id,str) or not re.fullmatch(r'[a-f0-9]{32}',self.event_id) or not isinstance(self.name,str) or not 1<=len(self.name)<=128 or any(ord(c)<32 or ord(c)==127 for c in self.name): raise ValueError('Invalid envelope identity')
        if not isinstance(self.occurred_at,str) or len(self.occurred_at)>64 or datetime.fromisoformat(self.occurred_at).utcoffset() is None: raise ValueError('Invalid event time')
        load_object(self.payload_json,max_bytes=maximum)
        return self

    @classmethod
    def from_dict(cls,value,*,maximum=65536):
        from .json_serialization import dumps
        if not isinstance(value,dict) or set(value)!={'id','name','occurred_at','payload'} or not isinstance(value['payload'],dict): raise ValueError('Invalid envelope')
        return cls(value['id'],value['name'],value['occurred_at'],dumps(value['payload'])).validate(maximum=maximum)

    def to_json(self,*,maximum=65536):
        from .json_serialization import dumps
        return dumps(self.validate(maximum=maximum).as_dict())

    @classmethod
    def from_json(cls,raw,*,maximum=65536):
        from .json_serialization import load_object
        if type(maximum) is not int or not 1<=maximum<=1048576: raise ValueError('Invalid budget')
        return cls.from_dict(load_object(raw,max_bytes=maximum+4096),maximum=maximum)

    def occurred_datetime(self):
        self.validate()
        return datetime.fromisoformat(self.occurred_at).astimezone(timezone.utc)

    def payload_bytes(self):
        return len(self.payload_json.encode('utf-8'))

    def digest(self):
        from .json_serialization import json_digest
        return json_digest(self.validate().as_dict())

    def with_payload(self,payload,*,maximum=65536):
        return EventEnvelope.from_dict({**self.as_dict(),'payload':payload},maximum=maximum)

    def project(self,fields,*,required=()):
        from .event_payload_projection import project_payload
        return self.with_payload(project_payload(self.payload(),fields,required=required))

    def matches(self,name,event_id=None):
        return self.name==name and (event_id is None or self.event_id==event_id)

    def age_seconds(self, now):
        if not isinstance(now, datetime) or now.utcoffset() is None:
            raise ValueError("Aware clock required")
        return (now.astimezone(timezone.utc)-self.occurred_datetime()).total_seconds()

    def within_window(self, start, end):
        if any(not isinstance(t,datetime) or t.utcoffset() is None for t in (start,end)) or start.astimezone(timezone.utc)>end.astimezone(timezone.utc):
            raise ValueError("Invalid window")
        return start.astimezone(timezone.utc)<=self.occurred_datetime()<end.astimezone(timezone.utc)

    def payload_has(self, *keys):
        data=self.validate().payload()
        return all(k in data for k in keys)

    def require_payload(self, *keys):
        data=self.validate().payload()
        return {k:data[k] for k in keys}

    def with_name(self, name):
        return EventEnvelope.from_dict({**self.as_dict(),"name":name})

    def payload_digest(self):
        from .json_serialization import json_digest
        return json_digest(self.validate().payload())

def _event_rows(rows, maximum):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid event budget")
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum or any(not isinstance(row,EventEnvelope) for row in rows):
        raise ValueError("Invalid event inventory")
    return tuple(row.validate() for row in rows)

def unique_envelopes(rows, *, maximum=1000):
    result={}
    for row in _event_rows(rows,maximum):
        if row.event_id in result and result[row.event_id].digest()!=row.digest():
            raise ValueError("Conflicting event identity")
        result.setdefault(row.event_id,row)
    return tuple(result.values())

def event_name_counts(rows, *, maximum=1000):
    from collections import Counter
    return dict(Counter(row.name for row in _event_rows(rows,maximum)))

def chronological_envelopes(rows, *, maximum=1000):
    return tuple(sorted(_event_rows(rows,maximum),key=lambda row:row.occurred_datetime()))

def replay_envelopes(rows, handler, *, maximum=1000):
    from .orm_tools import sync_call
    if not callable(handler):
        raise TypeError("Expected handler")
    rows=chronological_envelopes(unique_envelopes(rows,maximum=maximum),maximum=maximum)
    return tuple(sync_call(handler,row) for row in rows)

def envelope_index(rows, *, maximum=1000):
    return {row.event_id: row for row in unique_envelopes(rows, maximum=maximum)}


def envelope_select(rows, names, *, maximum=1000):
    names = frozenset(names)
    return tuple(row for row in unique_envelopes(rows, maximum=maximum) if row.name in names)


def envelope_window(rows, start, end, *, maximum=1000):
    if start > end:
        raise ValueError("invalid window")
    return tuple(row for row in chronological_envelopes(rows, maximum=maximum)
                 if start <= row.occurred_datetime() < end)


def envelope_documents(rows, *, maximum=1000):
    return tuple(row.as_dict() for row in unique_envelopes(rows, maximum=maximum))


def envelope_load_documents(documents, *, maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("invalid maximum")
    documents = tuple(islice(documents, maximum + 1))
    if len(documents) > maximum:
        raise ValueError("too many documents")
    return unique_envelopes((EventEnvelope.from_dict(doc) for doc in documents), maximum=maximum)


def envelope_inventory_digest(rows, *, maximum=1000):
    import hashlib
    values = sorted(row.digest() for row in unique_envelopes(rows, maximum=maximum))
    return hashlib.sha256("\n".join(values).encode()).hexdigest()


def envelope_merge(left, right, *, maximum=1000):
    from itertools import chain
    return unique_envelopes(chain(left, right), maximum=maximum)


def envelope_replay_authorized(rows, handler, *, actor, authorize, maximum=1000):
    from .orm_tools import sync_call
    selected = chronological_envelopes(unique_envelopes(rows, maximum=maximum), maximum=maximum)
    if actor is None or not callable(authorize) or not callable(handler):
        raise PermissionError("replay denied")
    if any(sync_call(authorize, actor, row) is not True for row in selected):
        raise PermissionError("replay denied")
    return tuple(sync_call(handler, row) for row in selected)


def envelope_replay_handlers(rows, handlers, *, maximum=1000):
    from .orm_tools import sync_call
    selected = chronological_envelopes(unique_envelopes(rows, maximum=maximum), maximum=maximum)
    if any(not callable(handlers.get(row.name)) for row in selected):
        raise ValueError("missing event handler")
    return tuple(sync_call(handlers[row.name], row) for row in selected)


def envelope_inventory_report(rows, *, maximum=1000):
    selected = unique_envelopes(rows, maximum=maximum)
    times = tuple(row.occurred_datetime() for row in selected)
    return {"count": len(selected), "names": event_name_counts(selected, maximum=maximum),
            "first": min(times, default=None), "last": max(times, default=None)}

def envelope_require_unique(rows,*,maximum=1000):
    rows=_event_rows(rows,maximum)
    if len({r.event_id for r in rows})!=len(rows): raise ValueError('Duplicate event')
    return rows

def envelope_require_names(rows,names,*,maximum=1000):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid event names')
    rows=envelope_require_unique(rows,maximum=maximum)
    if any(r.name not in names for r in rows): raise ValueError('Unapproved event name')
    return rows

def envelope_require_time(rows,*,start,end,maximum=1000):
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in (start,end)) or start>=end: raise ValueError('Invalid window')
    rows=envelope_require_unique(rows,maximum=maximum)
    if any(not r.within_window(start,end) for r in rows): raise ValueError('Event outside replay window')
    return rows

def envelope_require_budget(rows,*,max_payload_bytes,maximum=1000):
    if type(max_payload_bytes) is not int or not 0<=max_payload_bytes<=104857600: raise ValueError('Invalid budget')
    rows=envelope_require_unique(rows,maximum=maximum)
    if sum(r.payload_bytes() for r in rows)>max_payload_bytes: raise ValueError('Replay budget exceeded')
    return rows

def envelope_changes(before,after,*,maximum=1000):
    a,b=(envelope_index(v,maximum=maximum) for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k].digest()!=b[k].digest()))}

def envelope_require_append_only(before,after,*,maximum=1000):
    r=envelope_changes(before,after,maximum=maximum)
    if r['removed'] or r['changed']: raise ValueError('Event inventory changed')
    return r

def envelope_replay_plan(rows,*,names,start,end,max_payload_bytes,maximum=1000):
    rows=envelope_require_names(rows,names,maximum=maximum);rows=envelope_require_time(rows,start=start,end=end,maximum=maximum);rows=envelope_require_budget(rows,max_payload_bytes=max_payload_bytes,maximum=maximum)
    return chronological_envelopes(rows,maximum=maximum)

def envelope_replay_plan_report(rows,**policy):
    selected=envelope_replay_plan(rows,**policy)
    return {'ids':tuple(v.event_id for v in selected),'bytes':sum(v.payload_bytes() for v in selected),'digest':envelope_inventory_digest(selected,maximum=policy.get('maximum',1000))}

def envelope_replay_checked(rows,handler,*,actor,authorize,**policy):
    selected=envelope_replay_plan(rows,**policy)
    return envelope_replay_authorized(selected,handler,actor=actor,authorize=authorize,maximum=policy.get('maximum',1000))

def envelope_payload_sizes(rows,*,maximum=1000):
    return {v.event_id:v.payload_bytes() for v in envelope_require_unique(rows,maximum=maximum)}

def envelope_replay_checkpoint(rows,completed=(),*,maximum=1000):
    from itertools import islice
    inventory=envelope_index(rows,maximum=maximum);done=tuple(islice(completed,maximum+1))
    if len(done)>maximum or any(not isinstance(k,str) or k not in inventory for k in done) or len(set(done))!=len(done):raise ValueError('Invalid completed inventory')
    return {'digest':envelope_inventory_digest(inventory.values(),maximum=maximum),'completed':tuple(sorted(done))}

def envelope_replay_verify_checkpoint(rows,checkpoint,*,maximum=1000):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={'digest','completed'}:raise ValueError('Invalid checkpoint')
    expected=envelope_replay_checkpoint(rows,checkpoint['completed'],maximum=maximum)
    if expected['digest']!=checkpoint['digest']:raise ValueError('Inventory changed')
    return expected

def envelope_replay_pending(rows,checkpoint,*,maximum=1000):
    inventory=envelope_index(rows,maximum=maximum);state=envelope_replay_verify_checkpoint(inventory.values(),checkpoint,maximum=maximum);done=set(state['completed'])
    return tuple(v for v in chronological_envelopes(inventory.values(),maximum=maximum) if v.event_id not in done)

def envelope_replay_acknowledge(rows,checkpoint,event_id,*,maximum=1000):
    inventory=envelope_index(rows,maximum=maximum);state=envelope_replay_verify_checkpoint(inventory.values(),checkpoint,maximum=maximum)
    if event_id not in inventory:raise ValueError('Unknown event')
    return envelope_replay_checkpoint(inventory.values(),set(state['completed'])|{event_id},maximum=maximum)

def envelope_replay_checkpoint_report(rows,checkpoint,*,maximum=1000):
    inventory=envelope_index(rows,maximum=maximum);state=envelope_replay_verify_checkpoint(inventory.values(),checkpoint,maximum=maximum)
    return {'total':len(inventory),'completed':len(state['completed']),'pending':len(inventory)-len(state['completed'])}

def envelope_replay_require_complete(rows,checkpoint,*,maximum=1000):
    r=envelope_replay_checkpoint_report(rows,checkpoint,maximum=maximum)
    if r['pending']:raise RuntimeError('Replay incomplete')
    return r

def envelope_replay_checkpoint_batch(rows,checkpoint,*,size=100,maximum=1000):
    if type(size) is not int or not 1<=size<=1000:raise ValueError('Invalid batch size')
    return envelope_replay_pending(rows,checkpoint,maximum=maximum)[:size]

def envelope_replay_checkpoint_execute(rows,checkpoint,handler,save,*,size=100,maximum=1000):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(save):raise TypeError('Expected callbacks')
    inventory=envelope_index(rows,maximum=maximum);state=envelope_replay_verify_checkpoint(inventory.values(),checkpoint,maximum=maximum)
    for v in envelope_replay_checkpoint_batch(inventory.values(),state,size=size,maximum=maximum):
        sync_call(handler,v);state=envelope_replay_acknowledge(inventory.values(),state,v.event_id,maximum=maximum);sync_call(save,state)
    return state

def envelope_replay_checkpoint_merge(rows,left,right,*,maximum=1000):
    inventory=envelope_index(rows,maximum=maximum);a,b=(envelope_replay_verify_checkpoint(inventory.values(),v,maximum=maximum) for v in (left,right))
    return envelope_replay_checkpoint(inventory.values(),set(a['completed'])|set(b['completed']),maximum=maximum)

def envelope_replay_checkpoint_authorized(rows,checkpoint,handler,save,*,actor,authorize,size=100,maximum=1000):
    from .orm_tools import sync_call
    inventory=envelope_index(rows,maximum=maximum);pending=envelope_replay_checkpoint_batch(inventory.values(),checkpoint,size=size,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v) is not True for v in pending):raise PermissionError('Replay denied')
    return envelope_replay_checkpoint_execute(inventory.values(),checkpoint,handler,save,size=size,maximum=maximum)
