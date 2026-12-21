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
