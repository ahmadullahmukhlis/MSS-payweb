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

    def total(self):
        return len(self.events)

    def unique_names(self):
        return tuple(dict.fromkeys(self.names()))

    def assert_total(self,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if self.total()!=count: raise AssertionError('Unexpected event total')

    def assert_at_least(self,name,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if self.count(name)<count: raise AssertionError('Too few events')

    def assert_at_most(self,name,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if self.count(name)>count: raise AssertionError('Too many events')

    def assert_all_payloads(self,name,predicate):
        values=self.payloads(name)
        if not values or not all(predicate(v) is True for v in values): raise AssertionError('Payload assertion failed')

    def assert_no_payload(self,name,predicate):
        if any(predicate(v) for v in self.payloads(name)): raise AssertionError('Unexpected payload')

    def between(self,start,end):
        if not 0<=start<=end: raise ValueError('Invalid time window')
        return tuple(e for e in self.all() if start<=e.timestamp<=end)

    def assert_since(self,checkpoint,*names):
        if tuple(e.name for e in self.since(checkpoint))!=names: raise AssertionError('Unexpected event sequence')

    def assert_monotonic(self):
        from itertools import pairwise
        if any(a.timestamp>b.timestamp for a,b in pairwise(self.events)): raise AssertionError('Event clock moved backwards')

    def names_since(self,checkpoint):
        return tuple(e.name for e in self.since(checkpoint))

    def count_since(self,checkpoint,name):
        return sum(e.name==name for e in self.since(checkpoint))

    def payloads_since(self,checkpoint,name):
        return tuple(e.payload for e in self.since(checkpoint) if e.name==name)

    def assert_count_since(self,checkpoint,name,expected):
        if type(expected) is not int or expected<0: raise ValueError('Invalid event count')
        if self.count_since(checkpoint,name)!=expected: raise AssertionError('Unexpected checkpoint count')

    def assert_nothing_since(self,checkpoint):
        if self.since(checkpoint): raise AssertionError('Unexpected events after checkpoint')

    def assert_payload_since(self,checkpoint,name,predicate):
        if not callable(predicate): raise TypeError('Expected predicate')
        if not any(predicate(p) is True for p in self.payloads_since(checkpoint,name)): raise AssertionError('No matching payload after checkpoint')

    def assert_no_payload_since(self,checkpoint,name,predicate):
        if not callable(predicate): raise TypeError('Expected predicate')
        if any(predicate(p) is True for p in self.payloads_since(checkpoint,name)): raise AssertionError('Unexpected payload after checkpoint')

    def counts_since(self,checkpoint):
        return dict(Counter(self.names_since(checkpoint)))

    def first_since(self,checkpoint,name):
        return next((e for e in self.since(checkpoint) if e.name==name),None)

    def assert_no_names_since(self,checkpoint,*names):
        if set(self.names_since(checkpoint)) & set(names): raise AssertionError('Unexpected event after checkpoint')

    def assert_before(self,first,last):
        a,b=self.first_named(first),self.last_named(last)
        if a is None or b is None or self.names().index(first)>=len(self.events)-1-self.names()[::-1].index(last):
            raise AssertionError("Expected event before another")

    def assert_adjacent(self,first,last):
        from itertools import pairwise
        if not any(a==first and b==last for a,b in pairwise(self.names())):
            raise AssertionError("Expected adjacent events")

    def assert_counts(self,expected):
        if not isinstance(expected,dict) or any(not isinstance(k,str) or type(v) is not int or v<0 for k,v in expected.items()):
            raise ValueError("Invalid expected counts")
        if self.counts()!= {k:v for k,v in expected.items() if v}:
            raise AssertionError("Unexpected event counts")

    def assert_payload_at(self,name,index,expected):
        values=self.payloads(name)
        if type(index) is not int or not 0<=index<len(values) or values[index]!=expected:
            raise AssertionError("Unexpected indexed payload")

    def matching(self,name,predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        return tuple(e for e in self.named(name) if sync_call(predicate,deepcopy(e.payload)) is True)

    def assert_matching_count(self,name,predicate,count):
        if type(count) is not int or count<0:
            raise ValueError("Invalid count")
        if len(self.matching(name,predicate))!=count:
            raise AssertionError("Unexpected matching count")

    def duration(self,name):
        events=self.named(name)
        if not events:
            return None
        return events[-1].timestamp-events[0].timestamp

    def assert_duration_at_most(self,name,seconds):
        if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<0:
            raise ValueError("Invalid duration")
        value=self.duration(name)
        if value is None or not 0<=value<=seconds:
            raise AssertionError("Unexpected event duration")

    def last_since(self,checkpoint,name):
        return next((e for e in reversed(self.since(checkpoint)) if e.name==name),None)

    def assert_prefix_since(self,checkpoint,*names):
        if self.names_since(checkpoint)[:len(names)]!=names:
            raise AssertionError("Unexpected event prefix")

    def window(self, start, stop=None):
        """Return a bounded checkpoint interval, excluding its end."""
        stop = len(self.events) if stop is None else stop
        if type(start) is not int or type(stop) is not int or not 0 <= start <= stop <= len(self.events):
            raise ValueError("Invalid checkpoint interval")
        rows = self.events[start:stop]
        return tuple(deepcopy(rows) if self.copy_payload else rows)

    def assert_window_sequence(self, start, stop, *names):
        if tuple(event.name for event in self.window(start, stop)) != names:
            raise AssertionError("Unexpected event window sequence")

    def assert_window_counts(self, start, stop, expected):
        if not isinstance(expected, dict) or any(not isinstance(k, str) or type(v) is not int or v < 0 for k, v in expected.items()):
            raise ValueError("Invalid expected counts")
        actual = Counter(event.name for event in self.window(start, stop))
        if dict(actual) != {k: v for k, v in expected.items() if v}:
            raise AssertionError("Unexpected event window counts")

    def assert_window_payload(self, start, stop, name, predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        for event in self.window(start, stop):
            if event.name == name and sync_call(predicate, deepcopy(event.payload)) is True:
                return
        raise AssertionError("No matching payload in event window")

    def assert_window_duration(self, start, stop, maximum):
        if type(maximum) not in (int, float) or not math.isfinite(maximum) or maximum < 0:
            raise ValueError("Invalid duration")
        rows = self.window(start, stop)
        if not rows or any(a.timestamp > b.timestamp for a, b in zip(rows, rows[1:])) or rows[-1].timestamp - rows[0].timestamp > maximum:
            raise AssertionError("Unexpected event window duration")
