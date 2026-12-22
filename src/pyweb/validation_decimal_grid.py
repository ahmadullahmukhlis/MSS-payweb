"""Context-independent exact decimal grid validation."""
from fractions import Fraction
from .validation_numeric import number


def _bounded(value):
    if isinstance(value, str) and len(value) > 128:
        raise ValueError("Decimal input too long")
    d = number(value)
    parts = d.as_tuple()
    if len(parts.digits) > 128 or abs(parts.exponent) > 128:
        raise ValueError("Decimal outside precision budget")
    return Fraction(d)


def on_grid(value, *, minimum, maximum, step, anchor=None):
    """Check inclusive limits and exact step alignment without float arithmetic."""
    lo, hi, stride = map(_bounded, (minimum, maximum, step))
    if lo > hi or stride <= 0:
        raise ValueError("Invalid grid policy")
    origin = lo if anchor is None else _bounded(anchor)
    current = _bounded(value)
    return lo <= current <= hi and (current - origin) % stride == 0


def _grid_bounds(minimum, maximum, step, anchor):
    lo, hi, stride = map(_bounded, (minimum, maximum, step))
    if lo > hi or stride <= 0:
        raise ValueError("Invalid grid policy")
    origin = lo if anchor is None else _bounded(anchor)
    return origin, stride, -((origin-lo)//stride), (hi-origin)//stride


def grid_points(*, minimum, maximum, step, anchor=None, limit=1000):
    if type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError("Invalid grid budget")
    origin, stride, first, last = _grid_bounds(minimum, maximum, step, anchor)
    if last-first+1 > limit:
        raise ValueError("Grid exceeds budget")
    return tuple(origin+i*stride for i in range(first,last+1))


def grid_index(value, *, anchor, step):
    origin, stride, current = map(_bounded,(anchor,step,value))
    if stride <= 0:
        raise ValueError("Invalid step")
    index = (current-origin)/stride
    if index.denominator != 1:
        raise ValueError("Value is off grid")
    return int(index)


def grid_floor(value, *, anchor=0, step):
    a,s,v = map(_bounded,(anchor,step,value))
    if s <= 0:
        raise ValueError("Invalid step")
    return a+((v-a)//s)*s


def grid_ceil(value, *, anchor=0, step):
    a,s,v = map(_bounded,(anchor,step,value))
    if s <= 0:
        raise ValueError("Invalid step")
    return a-((a-v)//s)*s


def grid_nearest(value, *, anchor=0, step, ties="lower"):
    if ties not in ("lower","upper"):
        raise ValueError("Invalid tie policy")
    v = _bounded(value)
    lo = grid_floor(value,anchor=anchor,step=step)
    hi = grid_ceil(value,anchor=anchor,step=step)
    return hi if hi-v < v-lo or (hi-v == v-lo and ties == "upper") else lo


def grid_distance(value, *, anchor=0, step):
    return abs(_bounded(value)-grid_nearest(value,anchor=anchor,step=step))


def grid_count(*, minimum, maximum, step, anchor=None):
    _,_,first,last = _grid_bounds(minimum,maximum,step,anchor)
    return max(0,last-first+1)


def grid_value(index, *, anchor=0, step):
    if type(index) is not int or abs(index)>10**128:
        raise ValueError("Invalid index")
    a,s = map(_bounded,(anchor,step))
    if s <= 0:
        raise ValueError("Invalid step")
    return a+index*s


def grid_invalid_indices(values, **policy):
    if not isinstance(values,(list,tuple)) or len(values)>1000:
        raise ValueError("Invalid batch")
    _grid_bounds(policy["minimum"],policy["maximum"],policy["step"],policy.get("anchor"))
    return tuple(i for i,v in enumerate(values) if not on_grid(v,**policy))


def require_grid(value, **policy):
    if not on_grid(value,**policy):
        raise ValueError("Value outside decimal grid")
    return _bounded(value)

def grid_first(**policy):
    o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    return o+a*s if a<=b else None

def grid_last(**policy):
    o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    return o+b*s if a<=b else None

def grid_contains_all(values,**policy):
    return not grid_invalid_indices(values,**policy)

def grid_valid_indices(values,**policy):
    bad=set(grid_invalid_indices(values,**policy))
    return tuple(i for i in range(len(values)) if i not in bad)

def grid_clamp_nearest(value,*,minimum,maximum,step,anchor=None,ties='lower'):
    o,s,a,b=_grid_bounds(minimum,maximum,step,anchor)
    if a>b: raise ValueError('Empty grid')
    v=grid_nearest(value,anchor=minimum if anchor is None else anchor,step=step,ties=ties)
    return min(o+b*s,max(o+a*s,v))

def grid_position(value,**policy):
    v=require_grid(value,**policy);o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    return int((v-o)/s)-a

def grid_at_position(position,**policy):
    o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    if type(position) is not int or not 0<=position<=b-a: raise IndexError(position)
    return o+(a+position)*s

def grid_next(value,**policy):
    i=grid_position(value,**policy)+1
    return grid_at_position(i,**policy) if i<grid_count(**policy) else None

def grid_previous(value,**policy):
    i=grid_position(value,**policy)-1
    return grid_at_position(i,**policy) if i>=0 else None

def grid_batch_report(values,**policy):
    bad=grid_invalid_indices(values,**policy)
    return {'count':len(values),'invalid':bad,'valid':len(values)-len(bad)}

def grid_slice(start,stop,**policy):
    count=grid_count(**policy)
    if type(start) is not int or type(stop) is not int or not 0<=start<=stop<=count or stop-start>10000: raise ValueError('Invalid slice')
    return tuple(grid_at_position(i,**policy) for i in range(start,stop))

def grid_page(page,*,size=100,**policy):
    if type(page) is not int or page<1 or type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid page')
    count=grid_count(**policy);start=min(count,(page-1)*size)
    return {'total':count,'values':grid_slice(start,min(count,start+size),**policy)}

def grid_snap_batch(values,**policy):
    if not isinstance(values,(list,tuple)) or len(values)>1000: raise ValueError('Invalid batch')
    return tuple(grid_clamp_nearest(v,**policy) for v in values)

def grid_snap_report(values,**policy):
    rows=grid_snap_batch(values,**policy)
    return tuple({'index':i,'value':v,'delta':v-_bounded(values[i])} for i,v in enumerate(rows))

def grid_require_distinct(values,**policy):
    if not isinstance(values,(tuple,list)) or len(values)>1000: raise ValueError('Invalid batch')
    rows=tuple(require_grid(v,**policy) for v in values)
    if len(set(rows))!=len(rows): raise ValueError('Duplicate grid point')
    return rows

def grid_missing_positions(values,**policy):
    rows=grid_require_distinct(values,**policy);count=grid_count(**policy)
    if count>10000: raise ValueError('Grid exceeds budget')
    seen={int((v-_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))[0])/_bounded(policy['step']))-_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))[2] for v in rows}
    return tuple(i for i in range(count) if i not in seen)

def grid_require_contiguous(values,**policy):
    rows=grid_require_distinct(values,**policy);positions=sorted(int((v-_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))[0])/_bounded(policy['step']))-_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))[2] for v in rows)
    if any(b!=a+1 for a,b in zip(positions,positions[1:])): raise ValueError('Grid gap')
    return rows

def grid_fraction_document(value):
    v=_bounded(value)
    return {'numerator':v.numerator,'denominator':v.denominator}

def grid_coverage_report(values,**policy):
    rows=grid_require_distinct(values,**policy);count=grid_count(**policy)
    return {'total':count,'present':len(rows),'coverage':Fraction(len(rows),count) if count else None}

def grid_require_sum(values,expected,**policy):
    rows=grid_require_distinct(values,**policy)
    if sum(rows)!=_bounded(expected): raise ValueError('Unexpected grid sum')
    return rows
