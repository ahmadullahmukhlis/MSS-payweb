def _outcomes(values):
    if not isinstance(values,(list,tuple)) or len(values)>10000 or any(type(v) is not bool for v in values):
        raise ValueError("Invalid delivery outcomes")
    return values

def delivered_count(values):
    return sum(_outcomes(values))

def failed_count(values):
    return len(_outcomes(values))-delivered_count(values)

def failed_positions(values):
    return tuple(i for i,v in enumerate(_outcomes(values)) if not v)

def delivery_ratio(values):
    return delivered_count(values)/len(values) if _outcomes(values) else 0.0

def delivery_complete(values):
    return all(_outcomes(values))
