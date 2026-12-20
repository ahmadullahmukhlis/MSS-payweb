def _counts(hits,misses):
    if any(type(v) is not int or not 0<=v<2**63 for v in (hits,misses)):
        raise ValueError("Invalid counters")
    return hits+misses

def cache_requests(hits,misses):
    return _counts(hits,misses)

def hit_ratio(hits,misses):
    n=_counts(hits,misses)
    return hits/n if n else 0.0

def miss_ratio(hits,misses):
    n=_counts(hits,misses)
    return misses/n if n else 0.0

def hit_target_met(hits,misses,target_percent):
    if type(target_percent) is not int or not 0<=target_percent<=100:
        raise ValueError("Invalid target")
    return hits*100>=_counts(hits,misses)*target_percent

def cache_report(hits,misses):
    return {"requests":cache_requests(hits,misses),"hit_ratio":hit_ratio(hits,misses),"miss_ratio":miss_ratio(hits,misses)}
