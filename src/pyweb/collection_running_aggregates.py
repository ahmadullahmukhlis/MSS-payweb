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
