from math import fsum, isfinite, sqrt

def _pairs(values, weights):
    pairs=list(zip(values,weights,strict=True))
    if not pairs or any(not isfinite(v) or not isfinite(w) or w<0 for v,w in pairs) or fsum(w for v,w in pairs)<=0:
        raise ValueError('Invalid weighted sample')
    return pairs

def weighted_total(v,w):
    return fsum(x*y for x,y in _pairs(v,w))


def weighted_mean(v,w):
    p=_pairs(v,w)
    return fsum(x*y for x,y in p)/fsum(y for x,y in p)


def weighted_variance(v,w):
    p=_pairs(v,w)
    m=weighted_mean(*zip(*p))
    return fsum(y*(x-m)**2 for x,y in p)/fsum(y for x,y in p)


def weighted_stddev(v,w):
    return sqrt(weighted_variance(v,w))


def weighted_quantile(v,w,q):
    if not 0<=q<=1: raise ValueError('Invalid quantile')
    p=sorted((x,y) for x,y in _pairs(v,w) if y>0)
    target=q*fsum(y for x,y in p)
    acc=0
    for x,y in p:
        acc+=y
        if acc>=target: return x
    return p[-1][0]


def weighted_median(v,w):
    return weighted_quantile(v,w,0.5)


def weighted_normalize(v,w):
    p=_pairs(v,w)
    t=fsum(y for x,y in p)
    return [(x,y/t) for x,y in p]


def weighted_effective_size(v,w):
    p=weighted_normalize(v,w)
    return 1/fsum(y*y for x,y in p)


def weighted_min(v,w):
    return min(x for x,y in _pairs(v,w) if y>0)


def weighted_max(v,w):
    return max(x for x,y in _pairs(v,w) if y>0)
