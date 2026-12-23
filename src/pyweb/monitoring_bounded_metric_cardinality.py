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

def label_increment_many(counter,labels,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid budget")
    rows=tuple(islice(labels,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,str) or not v or len(v)>128 for v in rows): raise ValueError("Invalid labels")
    with counter.lock:
        for name in rows: counter.values[name if name in counter.allowed else "__other__"]+=1
    return len(rows)

def label_total(counter):
    return sum(counter.snapshot().values())

def label_fraction(counter,label):
    row=counter.snapshot()
    if label not in row: raise KeyError(label)
    total=sum(row.values())
    return row[label]/total if total else None

def label_other_ratio(counter):
    return label_fraction(counter,"__other__")

def label_reset(counter):
    with counter.lock:
        previous=dict(counter.values)
        counter.values=dict.fromkeys(counter.values,0)
    return previous

def label_merge(target,source):
    if target.allowed!=source.allowed: raise ValueError("Incompatible labels")
    row=source.snapshot()
    with target.lock:
        for k,v in row.items(): target.values[k]+=v
    return target

def label_top(counter,*,limit=10,include_other=False):
    if type(limit) is not int or not 1<=limit<=10000 or type(include_other) is not bool: raise ValueError("Invalid selection")
    rows=counter.snapshot()
    return tuple(sorted(((k,v) for k,v in rows.items() if include_other or k!="__other__"),key=lambda r:(-r[1],r[0]))[:limit])

def label_report(counter):
    rows=counter.snapshot();total=sum(rows.values())
    return {"counts":rows,"total":total,"active":sum(v>0 for k,v in rows.items() if k!="__other__"),"other_ratio":rows["__other__"]/total if total else None}

def label_require_cardinality(counter,*,maximum_other_ratio):
    if type(maximum_other_ratio) not in (int,float) or not 0<=maximum_other_ratio<=1: raise ValueError("Invalid ratio")
    report=label_report(counter)
    if report["other_ratio"] is not None and report["other_ratio"]>maximum_other_ratio: raise ValueError("Unknown label budget exceeded")
    return report

def label_delta(before,after,**policy):
    from .monitoring_counter_delta import counter_delta
    return counter_delta(before,after,**policy)
