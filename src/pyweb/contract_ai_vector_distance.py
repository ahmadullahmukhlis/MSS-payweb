import math

def vector_distance(left,right):
    """Compute Euclidean distance for bounded finite numeric vectors."""
    if not isinstance(left,(list,tuple)) or not isinstance(right,(list,tuple)) or not 1<=len(left)==len(right)<=4096:
        raise ValueError("Invalid dimensions")
    if any(type(v) not in (int,float) or not -1e100<=v<=1e100 for vector in (left,right) for v in vector):
        raise ValueError("Invalid component")
    return math.hypot(*(a-b for a,b in zip(left,right)))
