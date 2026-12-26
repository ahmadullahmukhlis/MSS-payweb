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


def running_paired_statistics(left, right, *, maximum=100000, sample=False):
    """Compute numerically stable prefix covariance and correlation in one pass."""
    from math import isfinite, sqrt
    if type(maximum) is not int or not 1 <= maximum <= 1000000 or type(sample) is not bool:
        raise ValueError("Invalid statistics options")
    mx = my = sx = sy = cross = 0.0
    output = []
    for n, (x, y) in enumerate(zip(left, right, strict=True), 1):
        if n > maximum:
            raise ValueError("Sample budget exceeded")
        if type(x) not in (int, float) or type(y) not in (int, float) or not isfinite(x) or not isfinite(y):
            raise ValueError("Invalid paired sample")
        dx, dy = x - mx, y - my
        mx += dx / n
        my += dy / n
        sx += dx * (x - mx)
        sy += dy * (y - my)
        cross += dx * (y - my)
        if not all(isfinite(v) for v in (mx, my, sx, sy, cross)):
            raise ValueError("Statistics overflow")
        divisor = n - int(sample)
        correlation = max(-1.0, min(1.0, cross / sqrt(sx) / sqrt(sy))) if sx > 0 and sy > 0 else None
        output.append({"count": n, "mean_x": mx, "mean_y": my,
                       "variance_x": max(0.0, sx) / divisor if divisor else None,
                       "variance_y": max(0.0, sy) / divisor if divisor else None,
                       "covariance": cross / divisor if divisor else None,
                       "correlation": correlation})
    return output
