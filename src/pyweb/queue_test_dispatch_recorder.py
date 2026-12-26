from copy import deepcopy

class RecordingQueue:
    def __init__(self,*,limit=1000):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.limit=limit
        self.handlers={}
        self.records=[]
    def register(self,name,handler,**options):
        self.handlers[name]=handler
    def dispatch(self,name,payload=None,delay=0,*,session=None):
        if session is not None:raise ValueError("Fake cannot emulate transactional dispatch")
        if name not in self.handlers:raise ValueError("Unknown job")
        if len(self.records)>=self.limit:raise RuntimeError("Recording limit exceeded")
        self.records.append((name,deepcopy(payload),delay))
        return len(self.records)
    def assert_dispatched(self,name,*,count=1):
        matches=[deepcopy(r) for r in self.records if r[0]==name]
        if len(matches)!=count:raise AssertionError("Unexpected job count")
        return matches

    def snapshot(self):
        return tuple(deepcopy(self.records))

    def matching(self,name=None,*,delay=None):
        return tuple(deepcopy(r) for r in self.records if (name is None or r[0]==name) and (delay is None or r[2]==delay))

    def dispatch_count(self,name=None):
        return len(self.matching(name))

    def payloads(self,name):
        return tuple(r[1] for r in self.matching(name))

    def assert_not_dispatched(self,name):
        self.assert_dispatched(name,count=0)

    def assert_payload(self,name,expected):
        if expected not in self.payloads(name):raise AssertionError("Expected payload absent")

    def assert_delayed(self,name,delay,*,count=1):
        if len(self.matching(name,delay=delay))!=count:raise AssertionError("Unexpected delayed job count")

    def assert_sequence(self,*names):
        if tuple(r[0] for r in self.records)!=names:raise AssertionError("Unexpected dispatch sequence")

    def remaining_capacity(self):
        return self.limit-len(self.records)

    def drain(self):
        result=self.snapshot()
        self.records.clear()
        return result

    def assert_nothing_dispatched(self):
        if self.records: raise AssertionError('Unexpected jobs')

    def assert_total(self,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if len(self.records)!=count: raise AssertionError('Unexpected total jobs')

    def names(self):
        return tuple(dict.fromkeys(r[0] for r in self.records))

    def first(self,name=None):
        return next(iter(self.matching(name)),None)

    def last(self,name=None):
        return next(iter(reversed(self.matching(name))),None)

    def assert_only(self,*names):
        if set(self.names())-set(names): raise AssertionError('Unexpected job names')

    def assert_payload_sequence(self,name,expected):
        from .json_serialization import json_equal
        if not json_equal(list(self.payloads(name)),list(expected)): raise AssertionError('Unexpected payload sequence')

    def assert_no_delay(self,name):
        rows=self.matching(name)
        if not rows or any(row[2]!=0 for row in rows): raise AssertionError('Unexpected job delay')

    def checkpoint(self):
        return len(self.records)

    def since(self,index):
        if type(index) is not int or not 0<=index<=len(self.records): raise ValueError('Invalid checkpoint')
        return tuple(deepcopy(self.records[index:]))

    def dispatch_batch(self,jobs):
        from itertools import islice
        rows=tuple(islice(jobs,self.limit+1))
        if len(rows)>self.remaining_capacity():raise RuntimeError('Recording limit exceeded')
        prepared=[]
        for row in rows:
            if not isinstance(row,(list,tuple)) or len(row)!=3 or row[0] not in self.handlers or type(row[2]) is not int or row[2]<0:raise ValueError('Invalid job')
            prepared.append((row[0],deepcopy(row[1]),row[2]))
        start=len(self.records);self.records.extend(prepared)
        return tuple(range(start+1,len(self.records)+1))

    def record_at(self,identity):
        if type(identity) is not int or not 1<=identity<=len(self.records):raise LookupError('Unknown recording')
        return deepcopy(self.records[identity-1])

    def dispatch_counts(self):
        from collections import Counter
        return dict(Counter(r[0] for r in self.records))

    def assert_counts(self,expected):
        if not isinstance(expected,dict) or any(type(n) is not int or n<0 for n in expected.values()):raise ValueError('Invalid counts')
        if self.dispatch_counts()!={k:v for k,v in expected.items() if v}:raise AssertionError('Unexpected dispatch counts')

    def assert_since_sequence(self,checkpoint,*names):
        if tuple(r[0] for r in self.since(checkpoint))!=names:raise AssertionError('Unexpected dispatch sequence')

    def assert_before(self,first,second):
        a=[i for i,r in enumerate(self.records) if r[0]==first];b=[i for i,r in enumerate(self.records) if r[0]==second]
        if not a or not b or max(a)>=min(b):raise AssertionError('Unexpected dispatch order')

    def assert_matching(self,name,predicate,*,count=1):
        from .orm_tools import sync_call
        if not callable(predicate) or type(count) is not int or count<0:raise ValueError('Invalid assertion')
        rows=[r for r in self.matching(name) if sync_call(predicate,r[1]) is True]
        if len(rows)!=count:raise AssertionError('Unexpected matching jobs')
        return tuple(rows)

    def delayed_records(self,*,minimum=1):
        if type(minimum) is not int or minimum<1:raise ValueError('Invalid delay')
        return tuple(r for r in self.snapshot() if r[2]>=minimum)

    def assert_delay_budget(self,maximum):
        if type(maximum) is not int or maximum<0:raise ValueError('Invalid delay budget')
        if any(r[2]>maximum for r in self.records):raise AssertionError('Unexpected delay')

    def recording_report(self):
        return {'total':len(self.records),'counts':self.dispatch_counts(),'delayed':len(self.delayed_records()),'remaining':self.remaining_capacity()}


def fake_queue_select(queue,predicate):
    """Select isolated recorded jobs by a strict boolean predicate."""
    from .orm_tools import sync_call
    if not isinstance(queue,RecordingQueue) or not callable(predicate):
        raise TypeError("Expected recording queue and predicate")
    rows=[]
    for name,payload,delay in queue.snapshot():
        decision=sync_call(predicate,name,deepcopy(payload),delay)
        if type(decision) is not bool:raise TypeError("Expected boolean predicate")
        if decision:rows.append((name,payload,delay))
    return tuple(rows)


def fake_queue_assert_count(queue,predicate,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    rows=fake_queue_select(queue,predicate)
    if len(rows)!=count:raise AssertionError("Unexpected matching jobs")
    return rows


def fake_queue_assert_any(queue,predicate):
    rows=fake_queue_select(queue,predicate)
    if not rows:raise AssertionError("No matching jobs")
    return rows


def fake_queue_assert_none(queue,predicate):
    return fake_queue_assert_count(queue,predicate,0)
