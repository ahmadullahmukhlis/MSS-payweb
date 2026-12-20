import math

def nearest_rank(samples, percentile):
    """Return a nearest-rank percentile from bounded nonnegative observations."""
    if not isinstance(samples,(list,tuple)) or not 1<=len(samples)<=100000:
        raise ValueError("Invalid samples")
    if any(type(v) not in (int,float) or not 0<=v<=1e15 for v in samples):
        raise ValueError("Invalid observation")
    if type(percentile) not in (int,float) or not 0<=percentile<=100:
        raise ValueError("Invalid percentile")
    rank=max(1,math.ceil(len(samples)*percentile/100))
    return sorted(samples)[rank-1]
