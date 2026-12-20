from collections import Counter,defaultdict
from itertools import islice
from math import isfinite
def frequencies(items):return dict(Counter(items))
def duplicates(items):return [k for k,n in Counter(items).items() if n>1]
def unique_by(items,key):
    seen=set();result=[]
    for item in items:
        k=key(item)
        if k not in seen:seen.add(k);result.append(item)
    return result
def group_by(items,key):
    result=defaultdict(list)
    for item in items:result[key(item)].append(item)
    return dict(result)
def index_by(items,key):
    result={}
    for item in items:
        k=key(item)
        if k in result:raise ValueError("Duplicate key")
        result[k]=item
    return result
def partition(items,predicate):
    yes=[];no=[]
    for item in items:(yes if predicate(item) else no).append(item)
    return yes,no
def sliding(items,size,step=1):
    if type(size) is not int or type(step) is not int or size<1 or step<1:raise ValueError("Invalid window")
    from collections import deque
    iterator=iter(items)
    window=deque(islice(iterator,size),maxlen=size)
    result=[]
    while len(window)==size:
        result.append(list(window))
        if step>=size:
            for _ in islice(iterator,step-size):pass
            window=deque(islice(iterator,size),maxlen=size)
        else:
            incoming=list(islice(iterator,step))
            if len(incoming)<step:break
            window.extend(incoming)
    return result
def running_total(items):
    total=0
    for item in items:
        total+=item
        yield total
def pairwise_difference(items):
    it=iter(items)
    try:prev=next(it)
    except StopIteration:return
    for current in it:
        yield current-prev
        prev=current
def zip_strict(*items):return list(zip(*items,strict=True))
def take_until(items,predicate):
    for item in items:
        if predicate(item):break
        yield item
def mode_all(items):
    counts=Counter(items)
    if not counts:return []
    highest=max(counts.values())
    return [k for k,v in counts.items() if v==highest]
