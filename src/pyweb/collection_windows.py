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
def consecutive_groups(items,key):
    from itertools import groupby
    return [(k,list(g)) for k,g in groupby(items,key)]
def insert_between(items,separator):
    it=iter(items)
    try:yield next(it)
    except StopIteration:return
    for item in it:
        yield separator
        yield item
def combinations_of(items,size):
    from itertools import combinations
    return combinations(items,_size(size))
def cartesian_rows(*items):
    from itertools import product
    return product(*items)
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
