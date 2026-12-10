from threading import Lock
class LabelCounter:
    def __init__(self,allowed,*,max_labels=128):
        names=frozenset(allowed)
        if type(max_labels) is not int or not 1<=max_labels<=10000 or len(names)>max_labels or any(not isinstance(n,str) or not n or n=="__other__" for n in names):raise ValueError("Invalid labels")
        self.allowed=names
        self.values=dict.fromkeys(names,0)
        self.values["__other__"]=0
        self.lock=Lock()
    def increment(self,label):
        with self.lock:self.values[label if label in self.allowed else "__other__"]+=1
    def snapshot(self):
        with self.lock:return dict(self.values)
