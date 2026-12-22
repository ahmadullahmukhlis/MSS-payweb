from bisect import bisect_right
from math import isfinite

def _edges(edges):
    e=tuple(edges)
    if any(not isfinite(x) for x in e) or any(a>=b for a,b in zip(e,e[1:])): raise ValueError('Invalid bucket edges')
    return e

def bucket_index(value,edges):
    if not isfinite(value): raise ValueError('Invalid observation')
    return bisect_right(_edges(edges),value)


def bucket_counts(values,edges):
    e=_edges(edges); result=[0]*(len(e)+1)
    for v in values: result[bucket_index(v,e)]+=1
    return result


def bucket_labels(edges):
    e=_edges(edges)
    return list(zip((None,)+e,e+(None,)))


def bucket_histogram(values,edges):
    e=_edges(edges)
    return dict(zip(bucket_labels(e),bucket_counts(values,e)))


def bucket_frequencies(values,edges):
    c=bucket_counts(values,edges); n=sum(c)
    return [x/n if n else 0.0 for x in c]


def bucket_cumulative(values,edges):
    from itertools import accumulate
    return list(accumulate(bucket_counts(values,edges)))


def bucket_mode(values,edges):
    e=_edges(edges); c=bucket_counts(values,e)
    return bucket_labels(e)[c.index(max(c))] if sum(c) else None


def bucket_nonempty(values,edges):
    return {k:v for k,v in bucket_histogram(values,edges).items() if v}


def bucket_groups(values,edges):
    e=_edges(edges); groups=[[] for _ in range(len(e)+1)]
    for v in values: groups[bucket_index(v,e)].append(v)
    return groups


def bucket_merge(left,right):
    a,b=list(left),list(right)
    if len(a)!=len(b) or any(type(x) is not int or x<0 for x in a+b): raise ValueError('Invalid counts')
    return [x+y for x,y in zip(a,b)]
