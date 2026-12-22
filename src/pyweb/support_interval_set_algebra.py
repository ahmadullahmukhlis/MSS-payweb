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
