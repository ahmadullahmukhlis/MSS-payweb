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
