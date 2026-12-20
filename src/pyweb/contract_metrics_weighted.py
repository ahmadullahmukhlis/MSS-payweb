import math
def _pairs(values,weights):
    if not isinstance(values,(list,tuple)) or not isinstance(weights,(list,tuple)) or len(values)!=len(weights) or len(values)>10000 or any(type(x) not in (int,float) or not -1e100<=x<=1e100 for x in (*values,*weights)) or any(w<0 for w in weights):
        raise ValueError("Invalid observations")
    return tuple(zip(values,weights))
def weighted_sum(values,weights):
    return math.fsum(v*w for v,w in _pairs(values,weights))
def weight_total(values,weights):
    return math.fsum(w for _,w in _pairs(values,weights))
def weighted_mean(values,weights):
    total=weight_total(values,weights)
    return weighted_sum(values,weights)/total if total else None
def weighted_variance(values,weights):
    mean=weighted_mean(values,weights)
    return math.fsum(w*(v-mean)**2 for v,w in _pairs(values,weights))/weight_total(values,weights) if mean is not None else None
def weighted_stddev(values,weights):
    variance=weighted_variance(values,weights)
    return math.sqrt(variance) if variance is not None else None
