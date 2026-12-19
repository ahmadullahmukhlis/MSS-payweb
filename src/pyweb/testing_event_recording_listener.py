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
