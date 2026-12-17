from dataclasses import dataclass
from time import monotonic
from collections import Counter
@dataclass(frozen=True)
class RecordedEvent:
    name:str
    payload:object
    timestamp:float
class EventRecorder:
    def __init__(self):self.events=[]
    def record(self,name,payload=None):
        if not isinstance(name,str) or not name:raise ValueError("Invalid event name")
        self.events.append(RecordedEvent(name,payload,monotonic()))
    def all(self):return tuple(self.events)
    def named(self,name):return tuple(e for e in self.events if e.name==name)
    def count(self,name):return len(self.named(name))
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
    def assert_payload(self,name,predicate):
        if not any(predicate(v) for v in self.payloads(name)):raise AssertionError("No matching payload")

    def assert_exact_order(self,*names):
        if self.names()!=list(names):raise AssertionError("Unexpected exact event order")

    def assert_nothing_dispatched(self):
        if self.events:raise AssertionError("Unexpected dispatched events")

    def counts(self):
        return dict(Counter(self.names()))

    def first_named(self,name):
        return next((e for e in self.events if e.name==name),None)

    def last_named(self,name):
        return next((e for e in reversed(self.events) if e.name==name),None)

    def assert_payload_sequence(self,name,expected):
        if self.payloads(name)!=list(expected):raise AssertionError("Unexpected payload sequence")

    def assert_only(self,*names):
        if set(self.names())-set(names):raise AssertionError("Unexpected event names")

    def checkpoint(self):
        return len(self.events)

    def since(self,checkpoint):
        if type(checkpoint) is not int or not 0<=checkpoint<=len(self.events):raise ValueError("Invalid checkpoint")
        return tuple(self.events[checkpoint:])

    def assert_dispatched_once(self,name):
        self.assert_count(name,1)
