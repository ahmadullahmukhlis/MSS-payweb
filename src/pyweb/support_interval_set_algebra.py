def _intervals(items):
    result=[]
    for a,b in sorted(items):
        if type(a) is not int or type(b) is not int or a>=b: raise ValueError('Expected nonempty integer half-open interval')
        if result and a<=result[-1][1]: result[-1]=(result[-1][0],max(b,result[-1][1]))
        else: result.append((a,b))
    return result

def interval_union(a,b):
    return _intervals(list(a)+list(b))


def interval_intersection(a,b):
    return _intervals((max(x,u),min(y,v)) for x,y in _intervals(a) for u,v in _intervals(b) if max(x,u)<min(y,v))


def interval_difference(a,b):
    remaining=_intervals(a)
    for u,v in _intervals(b):
        remaining=[part for x,y in remaining for part in ([(x,y)] if v<=x or u>=y else [(l,h) for l,h in ((x,min(y,u)),(max(x,v),y)) if l<h])]
    return remaining


def interval_complement(items,start,end):
    return interval_difference([(start,end)],items)


def interval_symmetric_difference(a,b):
    a,b=list(a),list(b)
    return interval_union(interval_difference(a,b),interval_difference(b,a))


def interval_measure(items):
    return sum(b-a for a,b in _intervals(items))


def interval_contains(items,point):
    return any(a<=point<b for a,b in _intervals(items))


def interval_covers(items,required):
    return not interval_difference(required,items)


def interval_gaps(items):
    v=_intervals(items)
    return [(b,c) for (_,b),(c,_) in zip(v,v[1:])]


def interval_clip(items,start,end):
    return interval_intersection(items,[(start,end)])


def interval_bounds(items):
    merged = _intervals(items)
    return (merged[0][0], merged[-1][1]) if merged else None


def interval_count(items):
    return len(_intervals(items))


def interval_overlap_measure(left, right):
    return interval_measure(interval_intersection(left, right))


def interval_disjoint(left, right):
    return not interval_intersection(left, right)


def interval_shift(items, delta):
    if type(delta) is not int:
        raise TypeError("Expected integer offset")
    return [(a+delta,b+delta) for a,b in _intervals(items)]


def interval_split(items, point):
    if type(point) is not int:
        raise TypeError("Expected integer boundary")
    merged = _intervals(items)
    return ([(a,min(b,point)) for a,b in merged if a < point],
            [(max(a,point),b) for a,b in merged if b > point])


def interval_allocate(items, size):
    """Allocate the first contiguous interval with sufficient capacity."""
    if type(size) is not int or size <= 0:
        raise ValueError("Invalid allocation size")
    for start,end in _intervals(items):
        if end-start >= size:
            return start,start+size
    return None


def interval_allocate_many(items, sizes, *, maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid allocation budget")
    requested = tuple(islice(sizes,maximum+1))
    if len(requested) > maximum or any(type(size) is not int or size <= 0 for size in requested):
        raise ValueError("Invalid allocation sizes")
    remaining = _intervals(items)
    allocated = []
    for size in requested:
        allocation = interval_allocate(remaining,size)
        if allocation is None:
            return None
        allocated.append(allocation)
        remaining = interval_difference(remaining,[allocation])
    return {"allocated": tuple(allocated), "remaining": tuple(remaining)}


def interval_coverage_ratio(items,start,end):
    if type(start) is not int or type(end) is not int or start >= end:
        raise ValueError("Invalid coverage interval")
    return interval_measure(interval_clip(items,start,end))/(end-start)


def interval_longest(items):
    merged = _intervals(items)
    return max(merged,key=lambda interval: interval[1]-interval[0],default=None)
