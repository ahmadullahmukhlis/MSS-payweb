from collections import Counter
from dataclasses import dataclass
from time import monotonic
from copy import deepcopy
import math

@dataclass(frozen=True)
class RecordedEvent:
    name:str
    payload:object
    timestamp:float

class EventRecorder:
    def __init__(self,*,limit=10000,copy_payload=False,clock=monotonic):
        if type(limit) is not int or not 1<=limit<=100000 or type(copy_payload) is not bool or not callable(clock):raise ValueError("Invalid recorder policy")
        self.events=[]
        self.limit,self.copy_payload,self.clock=limit,copy_payload,clock
    def record(self,name,payload=None):
        if not isinstance(name,str) or not 1<=len(name)<=200:raise ValueError("Invalid event name")
        if len(self.events)>=self.limit:raise RuntimeError("Event recorder full")
        timestamp=self.clock()
        if type(timestamp) not in (int,float) or not 0<=timestamp<2**53:raise ValueError("Invalid clock")
        self.events.append(RecordedEvent(name,deepcopy(payload) if self.copy_payload else payload,timestamp))
    def all(self):return tuple(deepcopy(self.events) if self.copy_payload else self.events)
    def named(self,name):return tuple(e for e in self.all() if e.name==name)
    def count(self,name):return sum(e.name==name for e in self.events)
    def names(self):return [e.name for e in self.events]
    def payloads(self,name):return [e.payload for e in self.named(name)]
    def clear(self):self.events.clear()
    def assert_dispatched(self,name):
        if not self.count(name):raise AssertionError("Event not dispatched: "+name)
    def assert_not_dispatched(self,name):
        if self.count(name):raise AssertionError("Unexpected event: "+name)
    def assert_count(self,name,count):
        if self.count(name)!=count:raise AssertionError("Unexpected event count")
    def assert_order(self,*names):
        iterator=iter(self.names())
        for name in names:
            if not any(n==name for n in iterator):raise AssertionError("Unexpected event order")
    def assert_sequence(self,*names):
        if self.names()!=list(names):raise AssertionError("Unexpected event sequence")
    def assert_payload(self,name,predicate):
        if not any(predicate(v) for v in self.payloads(name)):raise AssertionError("No matching payload")

    def assert_exact_order(self,*names):
        if self.names()!=list(names):raise AssertionError("Unexpected exact event order")

    def assert_nothing_dispatched(self):
        if self.events:raise AssertionError("Unexpected dispatched events")

    def counts(self):
        return dict(Counter(self.names()))

    def first_named(self,name):
        return next((e for e in self.all() if e.name==name),None)

    def last_named(self,name):
        return next((e for e in reversed(self.all()) if e.name==name),None)

    def assert_payload_sequence(self,name,expected):
        if self.payloads(name)!=list(expected):raise AssertionError("Unexpected payload sequence")

    def assert_only(self,*names):
        if set(self.names())-set(names):raise AssertionError("Unexpected event names")

    def checkpoint(self):
        return len(self.events)

    def since(self,checkpoint):
        if type(checkpoint) is not int or not 0<=checkpoint<=len(self.events):raise ValueError("Invalid checkpoint")
        return self.all()[checkpoint:]

    def assert_dispatched_once(self,name):
        self.assert_count(name,1)
