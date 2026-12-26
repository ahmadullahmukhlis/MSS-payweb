from itertools import islice,chain,accumulate
from collections import deque
def _size(n):
    if type(n) is not int or n<1:raise ValueError("Expected positive size")
    return n
def batched(items,size):
    it=iter(items);_size(size)
    while batch:=tuple(islice(it,size)):yield batch
def take(items,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    return list(islice(items,count))
def drop(items,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    return islice(items,count,None)
def interleave(*sources):
    from itertools import zip_longest
    sentinel=object()
    for row in zip_longest(*sources,fillvalue=sentinel):
        yield from (v for v in row if v is not sentinel)
def flatten_once(items):return chain.from_iterable(items)
def scan(items,combine,initial):return accumulate(items,combine,initial=initial)
def tail(items,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    return list(deque(items,maxlen=count))
def consecutive_groups(items,key,*,max_items=100000,max_groups=10000):
    from itertools import groupby
    from .orm_tools import sync_call
    if (type(max_items) is not int or not 0<=max_items<=1000000
            or type(max_groups) is not int or not 0<=max_groups<=100000 or not callable(key)):
        raise ValueError("Invalid grouping policy")
    def bounded():
        for index,item in enumerate(islice(items,max_items+1)):
            if index==max_items:raise ValueError("Group item budget exceeded")
            yield item
    result=[]
    for k,g in groupby(bounded(),lambda item:sync_call(key,item)):
        if len(result)>=max_groups:raise ValueError("Group count budget exceeded")
        result.append((k,list(g)))
    return result
def insert_between(items,separator):
    it=iter(items)
    try:yield next(it)
    except StopIteration:return
    for item in it:
        yield separator
        yield item
def _combinatorial_budget(max_inputs,max_results):
    if type(max_inputs) is not int or not 1<=max_inputs<=100000:
        raise ValueError("Invalid combinatorial input budget")
    if type(max_results) is not int or not 0<=max_results<=10000000:
        raise ValueError("Invalid combinatorial result budget")


def combinations_of(items,size,*,max_inputs=10000,max_results=1000000):
    from itertools import combinations
    from math import comb
    _combinatorial_budget(max_inputs,max_results)
    _size(size)
    pool=tuple(islice(items,max_inputs+1))
    if len(pool)>max_inputs:raise ValueError("Combination input budget exceeded")
    if size>len(pool):return iter(())
    # Avoid calculating an enormous exact integer when it is already over budget.
    k=min(size,len(pool)-size)
    count=1
    for i in range(1,k+1):
        count=count*(len(pool)-i+1)//i
        if count>max_results:raise ValueError("Combination result budget exceeded")
    if count>max_results:raise ValueError("Combination result budget exceeded")
    return combinations(pool,size)


def cartesian_rows(*items,max_inputs=10000,max_results=1000000):
    from itertools import product
    _combinatorial_budget(max_inputs,max_results)
    if len(items)>100:raise ValueError("Cartesian source limit exceeded")
    pools=[];used=0
    for source in items:
        pool=tuple(islice(source,max_inputs-used+1))
        used+=len(pool)
        if used>max_inputs:raise ValueError("Cartesian input budget exceeded")
        pools.append(pool)
        if not pool:return iter(())
    count=1
    for pool in pools:
        count*=len(pool)
        if count>max_results:raise ValueError("Cartesian result budget exceeded")
    if count>max_results:raise ValueError("Cartesian result budget exceeded")
    return product(*pools)
def enumerate_from(items,start=1):return enumerate(items,start)


def sliding_windows(items,size,*,stride=1,partial=False):
    if type(size) is not int or not 1<=size<=10000 or type(stride) is not int or not 1<=stride<=10000 or type(partial) is not bool:raise ValueError("Invalid window policy")
    it=iter(items)
    window=deque(islice(it,size))
    while window and (len(window)==size or partial):
        yield tuple(window)
        removed=min(stride,len(window))
        for _ in range(removed):window.popleft()
        if stride>removed:
            for _ in islice(it,stride-removed):pass
        window.extend(islice(it,size-len(window)))


def batch_exact(items,size):
    for group in batched(items,size):
        if len(group)!=size: raise ValueError('Incomplete batch')
        yield group


def batch_padded(items,size,*,fill=None):
    for group in batched(items,size): yield group+(fill,)*(size-len(group))


def window_transform(items,size,callback,*,stride=1,partial=False):
    if not callable(callback): raise TypeError('Expected callback')
    for row in sliding_windows(items,size,stride=stride,partial=partial): yield callback(row)


def window_sum(items,size,*,stride=1,partial=False):
    return window_transform(items,size,sum,stride=stride,partial=partial)


def window_average(items,size,*,stride=1,partial=False):
    return window_transform(items,size,lambda row:sum(row)/len(row),stride=stride,partial=partial)


def split_at(items,count):
    if type(count) is not int or not 0<=count<=100000: raise ValueError('Invalid split')
    it=iter(items)
    return tuple(islice(it,count)),it


def take_every(items,step,*,offset=0):
    if type(step) is not int or step<1 or type(offset) is not int or offset<0: raise ValueError('Invalid stride')
    return islice(items,offset,None,step)


def batch_indexed(items,size,*,start=0):
    if type(start) is not int or start<0: raise ValueError('Invalid starting index')
    return enumerate(batched(items,size),start)


def stream_zip_longest(*sources,fill=None):
    from itertools import zip_longest
    if not 1<=len(sources)<=100: raise ValueError('Invalid source count')
    return zip_longest(*sources,fillvalue=fill)


def bounded_collect(items,*,maximum=10000):
    if type(maximum) is not int or not 0<=maximum<=1000000: raise ValueError('Invalid collection budget')
    rows=list(islice(items,maximum+1))
    if len(rows)>maximum: raise ValueError('Collection exceeds budget')
    return rows

def window_min(items,size,*,stride=1,partial=False):
    return window_transform(items,size,min,stride=stride,partial=partial)

def window_max(items,size,*,stride=1,partial=False):
    return window_transform(items,size,max,stride=stride,partial=partial)

def window_median(items,size,*,stride=1,partial=False):
    from statistics import median
    return window_transform(items,size,median,stride=stride,partial=partial)

def window_range(items,size,*,stride=1,partial=False):
    return window_transform(items,size,lambda row:max(row)-min(row),stride=stride,partial=partial)

def window_count(items,size,predicate,*,stride=1,partial=False):
    if not callable(predicate): raise TypeError('Expected predicate')
    return window_transform(items,size,lambda row:sum(1 for x in row if predicate(x)),stride=stride,partial=partial)

def window_all(items,size,predicate,*,stride=1,partial=False):
    if not callable(predicate): raise TypeError('Expected predicate')
    return window_transform(items,size,lambda row:all(map(predicate,row)),stride=stride,partial=partial)

def window_any(items,size,predicate,*,stride=1,partial=False):
    if not callable(predicate): raise TypeError('Expected predicate')
    return window_transform(items,size,lambda row:any(map(predicate,row)),stride=stride,partial=partial)

def window_distinct_count(items,size,*,stride=1,partial=False):
    return window_transform(items,size,lambda row:len(set(row)),stride=stride,partial=partial)

def window_first(items,size,*,stride=1,partial=False):
    return window_transform(items,size,lambda row:row[0],stride=stride,partial=partial)

def window_last(items,size,*,stride=1,partial=False):
    return window_transform(items,size,lambda row:row[-1],stride=stride,partial=partial)

def window_variance(items,size,**options):
    from statistics import pvariance
    return window_transform(items,size,pvariance,**options)

def window_stddev(items,size,**options):
    from statistics import pstdev
    return window_transform(items,size,pstdev,**options)

def window_difference(items,size,**options):
    return window_transform(items,size,lambda row:row[-1]-row[0],**options)

def window_product(items,size,**options):
    from math import prod
    return window_transform(items,size,prod,**options)

def window_frequencies(items,size,**options):
    from collections import Counter
    return window_transform(items,size,lambda row:dict(Counter(row)),**options)

def window_quantile(items,size,q,**options):
    import math
    if type(q) not in (int,float) or not math.isfinite(q) or not 0<=q<=1: raise ValueError("Invalid quantile")
    def calculate(row):
        values=sorted(row); pos=(len(values)-1)*q; lo=int(pos); hi=math.ceil(pos)
        return values[lo] if lo==hi else values[lo]+(values[hi]-values[lo])*(pos-lo)
    return window_transform(items,size,calculate,**options)

def window_weighted_average(items,weights,**options):
    import math
    if not isinstance(weights,(list,tuple)) or not 1<=len(weights)<=10000 or any(type(w) not in (int,float) or not math.isfinite(w) or w<0 for w in weights) or not sum(weights): raise ValueError("Invalid weights")
    weights=tuple(weights)
    def calculate(row):
        active=weights[:len(row)]
        if not sum(active): raise ValueError("Zero window weight")
        return sum(v*w for v,w in zip(row,active))/sum(active)
    return window_transform(items,len(weights),calculate,**options)

def window_sorted(items,size,*,reverse=False,**options):
    if type(reverse) is not bool: raise TypeError("Invalid order")
    return window_transform(items,size,lambda row:tuple(sorted(row,reverse=reverse)),**options)

def window_monotonic(items,size,*,strict=False,**options):
    if type(strict) is not bool: raise TypeError("Invalid policy")
    return window_transform(items,size,lambda row:all(a<b if strict else a<=b for a,b in zip(row,row[1:])),**options)

def window_changes(items,size,**options):
    return window_transform(items,size,lambda row:sum(a!=b for a,b in zip(row,row[1:])),**options)

def session_windows(items, timestamp, *, gap, maximum_items=100000, maximum_window=10000):
    """Yield chronological event sessions separated by an inactivity gap.

    Timestamps are finite numeric values in a common unit. Events separated
    by exactly gap remain in the same session. Input is consumed once.
    """
    from math import isfinite
    from .orm_tools import sync_call
    if not callable(timestamp):
        raise TypeError("Expected timestamp callback")
    if type(gap) not in (int, float) or not isfinite(gap) or gap < 0:
        raise ValueError("Invalid session gap")
    if type(maximum_items) is not int or not 1 <= maximum_items <= 1000000:
        raise ValueError("Invalid event budget")
    if type(maximum_window) is not int or not 1 <= maximum_window <= 100000:
        raise ValueError("Invalid session budget")
    group = []
    start = previous = None
    for index, item in enumerate(items, 1):
        if index > maximum_items:
            raise ValueError("Event budget exceeded")
        current = sync_call(timestamp, item)
        if type(current) not in (int, float) or not isfinite(current):
            raise ValueError("Invalid event timestamp")
        if previous is not None and current < previous:
            raise ValueError("Events must be chronological")
        if group and current - previous > gap:
            yield {"start": start, "end": previous, "duration": previous - start,
                   "count": len(group), "items": tuple(group)}
            group = []
        if not group:
            start = current
        if len(group) >= maximum_window:
            raise ValueError("Session event budget exceeded")
        group.append(item)
        previous = current
    if group:
        yield {"start": start, "end": previous, "duration": previous - start,
               "count": len(group), "items": tuple(group)}
