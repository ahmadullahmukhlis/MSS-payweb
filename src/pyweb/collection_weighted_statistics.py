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

def weighted_covariance(x,y,w):
    a,b,weights=map(tuple,(x,y,w)); p=_pairs(a,weights); _pairs(b,weights)
    ma,mb=weighted_mean(a,weights),weighted_mean(b,weights)
    return fsum(weight*(v-ma)*(u-mb) for v,u,weight in zip(a,b,weights,strict=True))/fsum(weights)

def weighted_correlation(x,y,w):
    a,b,weights=map(tuple,(x,y,w)); denom=weighted_stddev(a,weights)*weighted_stddev(b,weights)
    if not denom: raise ValueError("Zero variance")
    return max(-1.0,min(1.0,weighted_covariance(a,b,weights)/denom))

def weighted_linear_fit(x,y,w):
    a,b,weights=map(tuple,(x,y,w)); variance=weighted_variance(a,weights)
    if not variance: raise ValueError("Zero predictor variance")
    slope=weighted_covariance(a,b,weights)/variance
    return {"slope":slope,"intercept":weighted_mean(b,weights)-slope*weighted_mean(a,weights)}

def weighted_mean_absolute_error(actual,predicted,weights):
    a,b=map(tuple,(actual,predicted))
    return weighted_mean([abs(x-y) for x,y in zip(a,b,strict=True)],weights)

def weighted_root_mean_square(values,weights):
    p=_pairs(values,weights)
    return sqrt(fsum(w*v*v for v,w in p)/fsum(w for v,w in p))

def weighted_cdf(values,weights,threshold):
    if not isfinite(threshold): raise ValueError("Invalid threshold")
    p=_pairs(values,weights)
    return fsum(w for v,w in p if v<=threshold)/fsum(w for v,w in p)

def weighted_trimmed_mean(values,weights,proportion):
    if type(proportion) not in (int,float) or not isfinite(proportion) or not 0<=proportion<.5: raise ValueError("Invalid trim")
    p=sorted(_pairs(values,weights)); total=fsum(w for v,w in p); low=total*proportion; high=total-low; pos=0; terms=[]
    for v,w in p:
        active=max(0,min(pos+w,high)-max(pos,low)); terms.append((v,active)); pos+=w
    return fsum(v*w for v,w in terms)/fsum(w for v,w in terms)

def weighted_quantiles(values,weights,quantiles):
    v,w=map(tuple,(values,weights))
    if not isinstance(quantiles,(list,tuple)) or len(quantiles)>1000: raise ValueError("Invalid quantile budget")
    return tuple(weighted_quantile(v,w,q) for q in quantiles)

def weighted_range(values,weights):
    v,w=map(tuple,(values,weights))
    return weighted_max(v,w)-weighted_min(v,w)

def weighted_summary(values,weights):
    v,w=map(tuple,(values,weights)); p=_pairs(v,w)
    return {"weight":fsum(w),"mean":weighted_mean(v,w),"variance":weighted_variance(v,w),"min":weighted_min(v,w),"max":weighted_max(v,w),"effective_size":weighted_effective_size(v,w)}
