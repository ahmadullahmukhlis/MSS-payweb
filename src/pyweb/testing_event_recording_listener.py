from copy import deepcopy
from itertools import islice

class EventRecorder:
    def __init__(self,*,limit=1000):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.limit=limit
        self.records=[]
    def attach(self,bus,name):
        if not isinstance(name,str) or not name or len(name)>200:raise ValueError("Invalid event")
        def record(payload):
            if len(self.records)>=self.limit:raise RuntimeError("Event recording limit exceeded")
            self.records.append((name,deepcopy(payload)))
        bus.listen(name,record)
        return record
    def snapshot(self):return tuple(deepcopy(self.records))
    def assert_emitted(self,name,*,count=1):
        if not isinstance(name,str) or not name or type(count) is not int or count<0:raise ValueError("Invalid event assertion")
        matches=[deepcopy(payload) for event,payload in self.records if event==name]
        if len(matches)!=count:raise AssertionError("Unexpected event count")
        return matches
    def assert_order(self,names):
        if isinstance(names,(str,bytes)):raise ValueError("Expected event sequence")
        expected=tuple(islice(names,self.limit+1))
        if len(expected)>self.limit or any(not isinstance(n,str) or not n for n in expected):raise ValueError("Invalid event sequence")
        if tuple(n for n,_ in self.records)!=expected:raise AssertionError("Unexpected event order")
    def reset(self):self.records.clear()

    def snapshot(self):
        return tuple(deepcopy(self.records))

    def event_names(self):
        return tuple(dict.fromkeys(name for name,_ in self.records))

    def counts(self):
        from collections import Counter
        return dict(Counter(name for name,_ in self.records))

    def payloads(self,name):
        return tuple(deepcopy(p) for n,p in self.records if n==name)

    def assert_not_emitted(self,name):
        return self.assert_emitted(name,count=0)

    def assert_sequence(self,names):
        if tuple(name for name,_ in self.records)!=tuple(names):raise AssertionError("Unexpected event sequence")
        return self.snapshot()

    def assert_payload(self,name,expected):
        if not any(p==expected for p in self.payloads(name)):raise AssertionError("Expected payload not emitted")
        return True

    def checkpoint(self):
        return len(self.records)

    def since(self,checkpoint):
        if type(checkpoint) is not int or not 0<=checkpoint<=len(self.records):raise ValueError("Invalid checkpoint")
        return tuple(deepcopy(self.records[checkpoint:]))

    def drain(self):
        rows=self.snapshot();self.reset()
        return rows

    def count(self,name=None):
        return len(self.snapshot()) if name is None else len(self.payloads(name))

    def remaining(self):
        return max(0,self.limit-self.count())

    def first(self,name):
        values=self.payloads(name)
        if not values: raise LookupError(name)
        return values[0]

    def last(self,name):
        values=self.payloads(name)
        if not values: raise LookupError(name)
        return values[-1]

    def assert_total(self,count):
        if self.count()!=count: raise AssertionError(f'expected {count} events, got {self.count()}')

    def assert_empty(self):
        self.assert_total(0)

    def assert_only(self,*names):
        unexpected=set(self.event_names())-set(names)
        if unexpected: raise AssertionError(f'unexpected events: {unexpected}')

    def assert_payload_sequence(self,name,expected):
        if list(self.payloads(name))!=list(expected): raise AssertionError('payload sequence differs')

    def assert_all_payloads(self,name,predicate):
        values=self.payloads(name)
        if not values or not all(predicate(v) for v in values): raise AssertionError('payload predicate failed')

    def has_payload(self,name,predicate):
        return any(predicate(p) for p in self.payloads(name))
