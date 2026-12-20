import math

def _validate(values,bounds):
    if not isinstance(values,(list,tuple)) or not isinstance(bounds,(list,tuple)) or len(values)>10000 or len(bounds)>1000:
        raise ValueError("Invalid histogram")
    if any(type(v) not in (int,float) or not -1e100<=v<=1e100 for v in (*values,*bounds)):
        raise ValueError("Invalid value")
    if any(a>=b for a,b in zip(bounds,bounds[1:])):
        raise ValueError("Bounds must increase")

def cumulative_buckets(values,bounds):
    _validate(values,bounds)
    return tuple(sum(v<=b for v in values) for b in bounds)

def exclusive_buckets(values,bounds):
    counts=cumulative_buckets(values,bounds)
    return tuple(b-a for a,b in zip((0,)+counts,counts+(len(values),)))

def histogram_overflow(values,bounds):
    return exclusive_buckets(values,bounds)[-1]

def histogram_count(values,bounds):
    _validate(values,bounds)
    return len(values)

def histogram_sum(values,bounds):
    _validate(values,bounds)
    return math.fsum(values)
