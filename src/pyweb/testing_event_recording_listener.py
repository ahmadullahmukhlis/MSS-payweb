from copy import deepcopy

class EventRecorder:
    def __init__(self,*,limit=1000):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid limit")
        self.limit=limit
        self.records=[]
    def attach(self,bus,name):
        if not isinstance(name,str) or not name:raise ValueError("Invalid event")
        def record(payload):
            if len(self.records)>=self.limit:raise RuntimeError("Event recording limit exceeded")
            self.records.append((name,deepcopy(payload)))
        bus.listen(name,record)
        return record
    def assert_emitted(self,name,*,count=1):
        matches=[deepcopy(payload) for event,payload in self.records if event==name]
        if len(matches)!=count:raise AssertionError("Unexpected event count")
        return matches
    def reset(self):self.records.clear()
