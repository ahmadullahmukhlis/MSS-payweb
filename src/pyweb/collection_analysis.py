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


def count_by(items,key):
    if not callable(key): raise TypeError('Expected key callback')
    return dict(Counter(key(v) for v in items))


def sum_by(items,key,value):
    if not callable(key) or not callable(value): raise TypeError('Expected callbacks')
    result={}
    for item in items:
        k=key(item);result[k]=result.get(k,0)+value(item)
    return result


def average_by(items,key,value):
    if not callable(key) or not callable(value): raise TypeError('Expected callbacks')
    result={}
    for item in items:
        k=key(item);total,n=result.get(k,(0,0));result[k]=(total+value(item),n+1)
    return {k:total/n for k,(total,n) in result.items()}


def min_by_group(items,key,value):
    return {k:min(rows,key=value) for k,rows in group_by(items,key).items()}


def max_by_group(items,key,value):
    return {k:max(rows,key=value) for k,rows in group_by(items,key).items()}


def group_transform(items,key,transform):
    if not callable(transform): raise TypeError('Expected transform')
    return {k:transform(tuple(v)) for k,v in group_by(items,key).items()}


def group_index(items,key,identity):
    return {k:index_by(v,identity) for k,v in group_by(items,key).items()}


def group_top(items,key,score,*,limit=10):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
    return {k:sorted(v,key=score,reverse=True)[:limit] for k,v in group_by(items,key).items()}


def group_percentages(items,key):
    counts=count_by(items,key);n=sum(counts.values())
    return {k:v/n for k,v in counts.items()} if n else {}


def group_merge(left,right):
    if not isinstance(left,dict) or not isinstance(right,dict): raise TypeError('Expected mappings')
    return {k:[*left.get(k,()),*right.get(k,())] for k in dict.fromkeys((*left,*right))}

def group_median(items,key,value):
    from statistics import median
    return {k:median(map(value,rows)) for k,rows in group_by(items,key).items()}

def group_range(items,key,value):
    result={}
    for k,rows in group_by(items,key).items():
        values=list(map(value,rows))
        result[k]=max(values)-min(values)
    return result

def group_distinct_counts(items,key,value):
    return {k:len(set(map(value,rows))) for k,rows in group_by(items,key).items()}

def group_modes(items,key,value):
    return {k:mode_all(map(value,rows)) for k,rows in group_by(items,key).items()}

def group_any(items,key,predicate):
    return {k:any(map(predicate,rows)) for k,rows in group_by(items,key).items()}

def group_all(items,key,predicate):
    return {k:all(map(predicate,rows)) for k,rows in group_by(items,key).items()}

def group_first(items,key):
    result={}
    for item in items: result.setdefault(key(item),item)
    return result

def group_last(items,key):
    return {key(item):item for item in items}

def group_bottom(items,key,score,*,limit=10):
    if type(limit) is not int or not 1<=limit<=1000: raise ValueError('Invalid limit')
    return {k:sorted(rows,key=score)[:limit] for k,rows in group_by(items,key).items()}

def group_filter(items,key,predicate):
    return {k:rows for k,rows in group_by(items,key).items() if predicate(k,tuple(rows))}

def group_variance(items,key,value):
    from statistics import pvariance
    return group_transform(items,key,lambda rows:pvariance(map(value,rows)))

def group_stddev(items,key,value):
    from statistics import pstdev
    return group_transform(items,key,lambda rows:pstdev(map(value,rows)))

def group_frequencies(items,key,value):
    return group_transform(items,key,lambda rows:dict(Counter(map(value,rows))))

def group_weighted_mean(items,key,value,weight):
    def mean(rows):
        pairs=[(value(r),weight(r)) for r in rows]
        if any(not isfinite(w) or w<0 for _,w in pairs) or not sum(w for _,w in pairs): raise ValueError("Invalid weights")
        return sum(v*w for v,w in pairs)/sum(w for _,w in pairs)
    return group_transform(items,key,mean)

def group_reduce(items,key,combine,initial):
    from functools import reduce
    from copy import deepcopy
    return group_transform(items,key,lambda rows:reduce(combine,rows,deepcopy(initial)))

def group_distinct(items,key,value):
    return group_transform(items,key,lambda rows:list(dict.fromkeys(map(value,rows))))

def group_partition(items,key,predicate):
    return group_transform(items,key,lambda rows:partition(rows,predicate))

def group_join(items,key,value,separator=','):
    if not isinstance(separator,str): raise TypeError("Expected separator")
    return group_transform(items,key,lambda rows:separator.join(map(value,rows)))

def group_rank(items,key,score,*,descending=True):
    if type(descending) is not bool: raise TypeError("Invalid ordering")
    return group_transform(items,key,lambda rows:list(enumerate(sorted(rows,key=score,reverse=descending),1)))

def group_quantile(items,key,value,q):
    from math import ceil
    if type(q) not in (int,float) or not isfinite(q) or not 0<=q<=1: raise ValueError("Invalid quantile")
    def calculate(rows):
        values=sorted(map(value,rows)); p=(len(values)-1)*q; a,b=int(p),ceil(p)
        return values[a] if a==b else values[a]+(values[b]-values[a])*(p-a)
    return group_transform(items,key,calculate)