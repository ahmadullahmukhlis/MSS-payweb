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
    return weighted_quantiles(v,w,[q])[0]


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

def _weighted_distribution(values,weights,maximum):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000000:
        raise ValueError("Invalid sample budget")
    rows=list(islice(zip(values,weights,strict=True),maximum+1))
    if len(rows)>maximum:raise ValueError("Weighted sample budget exceeded")
    if not rows or any(type(v) not in (int,float) or type(w) not in (int,float)
                       or not isfinite(v) or not isfinite(w) or w<0 for v,w in rows):
        raise ValueError("Invalid weighted sample")
    rows=sorted((v,w) for v,w in rows if w>0)
    if not rows:raise ValueError("Expected positive weight")
    try:total=fsum(w for _,w in rows)
    except OverflowError:raise ValueError("Weight exceeds numeric range") from None
    if not isfinite(total):raise ValueError("Weight exceeds numeric range")
    # Compensated positive sum preserves small weights between large weights.
    cumulative=[]
    running=correction=0.0
    for _,weight in rows:
        next_sum=running+weight
        if abs(running)>=abs(weight):correction+=(running-next_sum)+weight
        else:correction+=(weight-next_sum)+running
        running=next_sum
        cumulative.append(min(total,running+correction))
    cumulative[-1]=total
    return rows,cumulative,total


def weighted_quantiles(values,weights,quantiles,*,maximum=100000):
    """Inverse empirical CDF, one sort, original requested quantile order."""
    from bisect import bisect_left
    if not isinstance(quantiles,(list,tuple)) or len(quantiles)>1000:
        raise ValueError("Invalid quantile budget")
    if any(type(q) not in (int,float) or not isfinite(q) or not 0<=q<=1 for q in quantiles):
        raise ValueError("Invalid quantile")
    rows,cumulative,total=_weighted_distribution(values,weights,maximum)
    return tuple(rows[-1][0] if q==1 else rows[bisect_left(cumulative,q*total)][0] for q in quantiles)


def weighted_cdf_many(values,weights,thresholds,*,maximum=100000):
    """Evaluate the empirical CDF at multiple thresholds after one sort."""
    from bisect import bisect_right
    if not isinstance(thresholds,(list,tuple)) or len(thresholds)>1000 or any(
        type(v) not in (int,float) or not isfinite(v) for v in thresholds):
        raise ValueError("Invalid thresholds")
    rows,cumulative,total=_weighted_distribution(values,weights,maximum)
    support=[v for v,_ in rows]
    result=[]
    for threshold in thresholds:
        index=bisect_right(support,threshold)
        result.append(cumulative[index-1]/total if index else 0.0)
    return tuple(result)


def weighted_interval_mass(values,weights,lower,upper,*,maximum=100000):
    """Probability mass of the closed interval [lower, upper]."""
    from bisect import bisect_left,bisect_right
    if any(type(v) not in (int,float) or not isfinite(v) for v in (lower,upper)) or lower>upper:
        raise ValueError("Invalid interval")
    rows,cumulative,total=_weighted_distribution(values,weights,maximum)
    support=[v for v,_ in rows]
    left,right=bisect_left(support,lower),bisect_right(support,upper)
    # Sum the selected weights directly to avoid subtractive cancellation.
    return fsum(w for _,w in rows[left:right])/total


def weighted_range(values,weights):
    v,w=map(tuple,(values,weights))
    return weighted_max(v,w)-weighted_min(v,w)

def weighted_summary(values,weights):
    v,w=map(tuple,(values,weights)); p=_pairs(v,w)
    return {"weight":fsum(w),"mean":weighted_mean(v,w),"variance":weighted_variance(v,w),"min":weighted_min(v,w),"max":weighted_max(v,w),"effective_size":weighted_effective_size(v,w)}


def weighted_distribution_distance(left, left_weights, right, right_weights, *, maximum=100000):
    """Calculate weighted 1-Wasserstein and Kolmogorov-Smirnov distances."""
    a,ac,at=_weighted_distribution(left,left_weights,maximum)
    b,bc,bt=_weighted_distribution(right,right_weights,maximum)
    i=j=0
    pa=pb=area=ks=0.0
    previous=None
    while i<len(a) or j<len(b):
        value=min(a[i][0] if i<len(a) else float("inf"),
                  b[j][0] if j<len(b) else float("inf"))
        if previous is not None:
            area+=(value-previous)*abs(pa-pb)
        while i<len(a) and a[i][0]==value:
            pa=ac[i]/at
            i+=1
        while j<len(b) and b[j][0]==value:
            pb=bc[j]/bt
            j+=1
        ks=max(ks,abs(pa-pb))
        previous=value
    if not isfinite(area):
        raise ValueError("Distribution distance exceeds numeric range")
    return {"wasserstein":area,"ks":ks}
