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
