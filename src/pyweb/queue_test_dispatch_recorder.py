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
