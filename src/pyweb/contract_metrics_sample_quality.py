import math
def _values(values):
    if not isinstance(values,(list,tuple)) or len(values)>10000 or any(v is not None and (type(v) not in (int,float) or not -1e100<=v<=1e100) for v in values):
        raise ValueError("Invalid samples")
    return values
def valid_samples(values):
    return tuple(v for v in _values(values) if v is not None)
def missing_sample_count(values):
    return sum(v is None for v in _values(values))
def sample_completeness(values):
    return len(valid_samples(values))/len(values) if _values(values) else 1.0
def missing_sample_positions(values):
    return tuple(i for i,v in enumerate(_values(values)) if v is None)
def sample_mean(values):
    items=valid_samples(values)
    return math.fsum(items)/len(items) if items else None
