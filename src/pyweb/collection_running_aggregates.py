from itertools import accumulate
from collections import deque
from math import fsum

def running_sum(values):
    return list(accumulate(values))


def running_product(values):
    from operator import mul
    return list(accumulate(values,mul))


def running_min(values):
    return list(accumulate(values,min))


def running_max(values):
    return list(accumulate(values,max))


def running_mean(values):
    return [total/i for i,total in enumerate(accumulate(values),1)]


def rolling_sum(values,size):
    if type(size) is not int or size<1: raise ValueError('Invalid window')
    window=deque(); total=0; result=[]
    for value in values:
        window.append(value); total+=value
        if len(window)>size: total-=window.popleft()
        if len(window)==size: result.append(total)
    return result


def rolling_mean(values,size):
    return [x/size for x in rolling_sum(values,size)]


def running_count(values,predicate=bool):
    return list(accumulate(int(bool(predicate(v))) for v in values))


def running_delta(values):
    from itertools import pairwise
    return [b-a for a,b in pairwise(values)]


def running_share(values):
    values=list(values); total=fsum(values)
    if total==0: raise ValueError('Zero total')
    return [x/total for x in running_sum(values)]

def running_variance(values):
    count=0; mean=0.0; m2=0.0; result=[]
    from math import isfinite
    for x in values:
        if not isfinite(x): raise ValueError("Nonfinite sample")
        count+=1; delta=x-mean; mean+=delta/count; m2+=delta*(x-mean); result.append(max(0.0,m2/count))
    return result

def running_stddev(values):
    from math import sqrt
    return [sqrt(v) for v in running_variance(values)]

def running_distinct(values):
    seen=set(); result=[]
    for value in values: seen.add(value); result.append(len(seen))
    return result

def running_range(values):
    result=[]
    for i,v in enumerate(values):
        if i==0: low=high=v
        else: low=min(low,v); high=max(high,v)
        result.append(high-low)
    return result

def running_weighted_mean(values,weights):
    from math import isfinite
    sumw=0.0; mean=0.0; result=[]
    for v,w in zip(values,weights,strict=True):
        if not isfinite(v) or not isfinite(w) or w<0: raise ValueError("Invalid sample")
        sumw+=w
        if w: mean+=(v-mean)*w/sumw
        result.append(mean if sumw else None)
    return result

def running_rate(numerators,denominators):
    a=b=0; result=[]
    for n,d in zip(numerators,denominators,strict=True):
        if d<0 or n<0 or n>d: raise ValueError("Invalid rate counts")
        a+=n; b+=d; result.append(a/b if b else None)
    return result

def running_drawdown(values):
    result=[]
    for i,v in enumerate(values):
        if v<0: raise ValueError("Expected nonnegative series")
        peak=v if i==0 else max(peak,v)
        result.append((peak-v)/peak if peak else 0.0)
    return result

def running_streak(values,predicate=bool):
    if not callable(predicate): raise TypeError("Expected predicate")
    result=[]; count=0
    for v in values: count=count+1 if predicate(v) else 0; result.append(count)
    return result

def exponential_moving_mean(values,alpha):
    from math import isfinite
    if type(alpha) not in (int,float) or not isfinite(alpha) or not 0<alpha<=1: raise ValueError("Invalid smoothing factor")
    result=[]
    for value in values:
        if not isfinite(value): raise ValueError("Nonfinite sample")
        result.append(value if not result else alpha*value+(1-alpha)*result[-1])
    return result

def running_zscore(values):
    from math import sqrt,isfinite
    count=0; mean=0.0; m2=0.0; result=[]
    for v in values:
        if not isfinite(v): raise ValueError("Nonfinite sample")
        count+=1; delta=v-mean; mean+=delta/count; m2+=delta*(v-mean); variance=max(0,m2/count)
        result.append((v-mean)/sqrt(variance) if variance else 0.0)
    return result
