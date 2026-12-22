"""Validate event-specific scalar payload schemas before checked publication."""
from math import isfinite
from .distributed_broadcast_payload_validation import checked_publish

class EventSchemas:
    def __init__(self,rules,*,max_bytes=16384):
        if not isinstance(rules,dict) or not 1<=len(rules)<=100 or type(max_bytes) is not int or not 1<=max_bytes<=1048576:
            raise ValueError("Invalid event registry")
        self.rules={}
        self.max_bytes=max_bytes
        for event,fields in rules.items():
            if not isinstance(event,str) or not 1<=len(event)<=100 or not isinstance(fields,dict) or len(fields)>64 or any(not isinstance(k,str) or not k or t not in (str,int,float,bool,type(None)) for k,t in fields.items()):
                raise ValueError("Invalid event schema")
            self.rules[event]=dict(fields)
    def publish(self,transport,channel,event,payload):
        if not isinstance(event,str) or event not in self.rules or not isinstance(payload,dict) or payload.keys()!=self.rules[event].keys():
            raise ValueError("Event schema mismatch")
        for key,value in payload.items():
            if type(value) is not self.rules[event][key] or (type(value) is float and not isfinite(value)) or (type(value) is int and abs(value)>2**53-1):
                raise ValueError("Invalid event field")
        return checked_publish(transport,channel,event,payload,max_bytes=self.max_bytes)

    def names(self):
        return tuple(self.rules)

    def has(self,event):
        return isinstance(event,str) and event in self.rules

    def fields(self,event):
        return dict(self.rules[event])

    def catalog(self):
        return {name:{k:t.__name__ for k,t in fields.items()} for name,fields in self.rules.items()}

    def validate(self,event,payload):
        from .json_serialization import dumps
        if not self.has(event) or not isinstance(payload,dict) or payload.keys()!=self.rules[event].keys(): raise ValueError('Event schema mismatch')
        for k,v in payload.items():
            if type(v) is not self.rules[event][k] or type(v) is float and not isfinite(v) or type(v) is int and abs(v)>2**53-1: raise ValueError('Invalid event field')
        if len(dumps({'event':event,'payload':payload}).encode())>self.max_bytes: raise ValueError('Event exceeds budget')
        return dict(payload)

    def valid(self,event,payload):
        try: self.validate(event,payload)
        except (TypeError,ValueError,UnicodeError): return False
        return True

    def with_schema(self,event,fields):
        return EventSchemas({**self.rules,event:fields},max_bytes=self.max_bytes)

    def without_schema(self,event):
        return EventSchemas({n:f for n,f in self.rules.items() if n!=event},max_bytes=self.max_bytes)

    def validate_many(self,events):
        if not isinstance(events,(tuple,list)) or not 1<=len(events)<=100: raise ValueError('Invalid event batch')
        return tuple((name,self.validate(name,payload)) for name,payload in events)

    def publish_many(self,transport,channel,events):
        rows=self.validate_many(events)
        return tuple(self.publish(transport,channel,name,payload) for name,payload in rows)

    def event_count(self):
        return len(self.rules)

    def field_count(self,event):
        return len(self.fields(event))

    def missing_fields(self,event,payload):
        if not isinstance(payload,dict): raise ValueError('Expected payload')
        return tuple(k for k in self.fields(event) if k not in payload)

    def unexpected_fields(self,event,payload):
        if not isinstance(payload,dict): raise ValueError('Expected payload')
        return tuple(k for k in payload if k not in self.fields(event))

    def field_type_errors(self,event,payload):
        if not isinstance(payload,dict): raise ValueError('Expected payload')
        fields=self.fields(event)
        return tuple(k for k,v in payload.items() if k in fields and (type(v) is not fields[k] or type(v) is float and not isfinite(v) or type(v) is int and abs(v)>2**53-1))

    def payload_report(self,event,payload):
        return {'missing':self.missing_fields(event,payload),'unexpected':self.unexpected_fields(event,payload),'invalid_types':self.field_type_errors(event,payload),'valid':self.valid(event,payload)}

    def schema_changes(self,other):
        if not isinstance(other,EventSchemas): raise TypeError('Expected registry')
        a,b=self.catalog(),other.catalog()
        return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

    def require_events(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or any(not self.has(n) for n in names): raise ValueError('Required event missing')
        return tuple(names)

    def select_schemas(self,names):
        names=self.require_events(names)
        return EventSchemas({n:self.fields(n) for n in names},max_bytes=self.max_bytes)

    def payload_size(self,event,payload):
        from .json_serialization import dumps
        return len(dumps({'event':event,'payload':self.validate(event,payload)}).encode())

def versioned_event_registry(registries):
    if not isinstance(registries,dict) or not 1<=len(registries)<=32 or any(type(k) is not int or k<1 or not isinstance(v,EventSchemas) for k,v in registries.items()):raise ValueError("Invalid registry")
    return dict(registries)

def versioned_event_validate(registries,version,event,payload):
    rows=versioned_event_registry(registries)
    if type(version) is not int or version not in rows:raise ValueError("Unknown version")
    return {"version":version,"event":event,"payload":rows[version].validate(event,payload)}

def versioned_event_document(registries,version,event,payload):
    import json
    row=versioned_event_validate(registries,version,event,payload)
    return json.dumps(row,allow_nan=False,separators=(",",":"),ensure_ascii=False)

def versioned_event_decode(registries,raw):
    import json
    if not isinstance(raw,str) or len(raw.encode())>1048576:raise ValueError("Invalid envelope")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate key")
            result[k]=v
        return result
    row=json.loads(raw,object_pairs_hook=pairs)
    if not isinstance(row,dict) or set(row)!={"version","event","payload"}:raise ValueError("Invalid envelope")
    return versioned_event_validate(registries,**row)

def versioned_event_publish(registries,transport,channel,version,event,payload,*,actor,authorize):
    from .orm_tools import sync_call
    row=versioned_event_validate(registries,version,event,payload)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,channel,event,version) is not True:raise PermissionError("Publication denied")
    return checked_publish(transport,channel,event,{"version":version,"payload":row["payload"]},max_bytes=registries[version].max_bytes)

def versioned_event_catalog(registries):
    return {k:v.catalog() for k,v in versioned_event_registry(registries).items()}

def versioned_event_changes(registries,previous,current):
    rows=versioned_event_registry(registries)
    return rows[previous].schema_changes(rows[current])

def versioned_event_require_compatible(registries,previous,current):
    report=versioned_event_changes(registries,previous,current)
    if report["removed"] or report["changed"]:raise ValueError("Schema compatibility broken")
    return report

def versioned_event_latest(registries,event):
    rows=versioned_event_registry(registries)
    return max((k for k,v in rows.items() if v.has(event)),default=None)

def versioned_event_dispatch(registries,raw,handlers):
    from .orm_tools import sync_call
    row=versioned_event_decode(registries,raw);key=(row["version"],row["event"])
    if key not in handlers or not callable(handlers[key]):raise LookupError("Event handler unavailable")
    return sync_call(handlers[key],row["payload"])
