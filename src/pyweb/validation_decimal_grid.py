from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN

def _values(value, step):
    value, step = Decimal(str(value)), Decimal(str(step))
    if not value.is_finite() or not step.is_finite() or step <= 0:
        raise ValueError('Expected finite value and positive step')
    return value, step

def grid_floor(value,step,*,anchor=0):
    return anchored_grid_floor(value,step,origin=anchor)


def grid_ceiling(value,step):
    v,s=_values(value,step)
    return (v/s).to_integral_value(rounding=ROUND_CEILING)*s


def grid_nearest(value,step,*,anchor=0,ties='even'):
    policy={'even':'even','upper':'up','lower':'down','up':'up','down':'down'}
    if not isinstance(ties,str) or ties not in policy:
        raise ValueError('Invalid tie policy')
    return anchored_grid_round(value,step,origin=anchor,ties=policy[ties])


def grid_aligned(value,step):
    v,s=_values(value,step)
    return v%s==0


def grid_remainder(value,step):
    v,s=_values(value,step)
    return v-grid_floor(v,s)


def grid_distance(value,step,*,anchor=0):
    v,s,o=exact_grid_parameters(value,step,origin=anchor)
    with localcontext() as ctx:
        ctx.prec=2048
        return abs(v-grid_nearest(v,s,anchor=o))


def grid_index(value,step,*,anchor=0):
    return anchored_grid_index(value,step,origin=anchor)


def grid_value(index,step,*,anchor=0):
    if type(index) is not int: raise TypeError('Expected integer index')
    return anchored_grid_value(index,step,origin=anchor)


def grid_bounds(value,step):
    return grid_floor(value,step),grid_ceiling(value,step)


def grid_next(value,step,*,minimum=None,maximum=None,anchor=None):
    if minimum is None and maximum is None:
        origin=0 if anchor is None else anchor
        return anchored_grid_value(anchored_grid_index(anchored_grid_floor(value,step,origin=origin),step,origin=origin)+1,step,origin=origin)
    if minimum is None or maximum is None:
        raise ValueError("Both grid bounds required")
    policy=dict(minimum=minimum,maximum=maximum,step=step,anchor=anchor)
    i=grid_position(value,**policy)+1
    return grid_at_position(i,**policy) if i<grid_count(**policy) else None

from fractions import Fraction
from decimal import localcontext

def exact_grid_parameters(value, step, *, origin=0):
    """Reject unbounded decimal exponents before rational arithmetic."""
    result=[]
    for raw in (value,step,origin):
        if type(raw) not in (int,str,Decimal) or len(str(raw))>256:
            raise ValueError("Expected bounded exact decimal")
        d=Decimal(str(raw))
        if not d.is_finite() or abs(d.as_tuple().exponent)>256 or len(d.as_tuple().digits)>256:
            raise ValueError("Invalid decimal")
        result.append(d)
    if result[1]<=0:
        raise ValueError("Positive step required")
    return tuple(result)

def anchored_grid_index(value, step, *, origin=0):
    v,s,o=exact_grid_parameters(value,step,origin=origin)
    ratio=(Fraction(v)-Fraction(o))/Fraction(s)
    if ratio.denominator!=1:
        raise ValueError("Off-grid value")
    return ratio.numerator

def anchored_grid_value(index, step, *, origin=0):
    if type(index) is not int or index.bit_length()>2048:
        raise ValueError("Invalid grid index")
    _,s,o=exact_grid_parameters(0,step,origin=origin)
    with localcontext() as ctx:
        ctx.prec=2048
        return o+index*s

def anchored_grid_floor(value, step, *, origin=0):
    v,s,o=exact_grid_parameters(value,step,origin=origin)
    ratio=(Fraction(v)-Fraction(o))/Fraction(s)
    return anchored_grid_value(ratio.numerator//ratio.denominator,s,origin=o)

def anchored_grid_ceiling(value, step, *, origin=0):
    v,s,o=exact_grid_parameters(value,step,origin=origin)
    ratio=(Fraction(v)-Fraction(o))/Fraction(s)
    return anchored_grid_value(-((-ratio.numerator)//ratio.denominator),s,origin=o)

def anchored_grid_round(value, step, *, origin=0, ties="even"):
    v,s,o=exact_grid_parameters(value,step,origin=origin)
    ratio=(Fraction(v)-Fraction(o))/Fraction(s)
    low=ratio.numerator//ratio.denominator
    if ties not in ("even","up","down"):
        raise ValueError("Invalid tie policy")
    half=ratio-low
    index=low+int(half>Fraction(1,2) or half==Fraction(1,2) and (ties=="up" or ties=="even" and low%2!=0))
    return anchored_grid_value(index,s,origin=o)

def anchored_grid_interval(minimum, maximum, step, *, origin=0):
    lo=anchored_grid_ceiling(minimum,step,origin=origin)
    hi=anchored_grid_floor(maximum,step,origin=origin)
    if Decimal(str(minimum))>Decimal(str(maximum)):
        raise ValueError("Reversed interval")
    if lo>hi:
        return None
    return (anchored_grid_index(lo,step,origin=origin),anchored_grid_index(hi,step,origin=origin))

def anchored_grid_count(minimum, maximum, step, *, origin=0):
    interval=anchored_grid_interval(minimum,maximum,step,origin=origin)
    return 0 if interval is None else interval[1]-interval[0]+1

def anchored_grid_values(minimum, maximum, step, *, origin=0, limit=1000):
    if type(limit) is not int or not 1<=limit<=10000:
        raise ValueError("Invalid enumeration limit")
    interval=anchored_grid_interval(minimum,maximum,step,origin=origin)
    if interval is None:
        return ()
    if interval[1]-interval[0]+1>limit:
        raise ValueError("Grid exceeds enumeration budget")
    return tuple(anchored_grid_value(i,step,origin=origin) for i in range(interval[0],interval[1]+1))

def anchored_grid_validate(value, step, *, origin=0, minimum=None, maximum=None):
    try:
        anchored_grid_index(value,step,origin=origin)
        v=Decimal(str(value))
        return (minimum is None or v>=Decimal(str(minimum))) and (maximum is None or v<=Decimal(str(maximum)))
    except (ValueError,ArithmeticError,TypeError):
        return False

def grid_ceil(value,step,*,anchor=0):
    return anchored_grid_ceiling(value,step,origin=anchor)


def grid_points(*,minimum,maximum,step,anchor=None,limit=1000):
    origin=minimum if anchor is None else anchor
    return anchored_grid_values(minimum,maximum,step,origin=origin,limit=limit)


def grid_count(*,minimum,maximum,step,anchor=None):
    origin=minimum if anchor is None else anchor
    return anchored_grid_count(minimum,maximum,step,origin=origin)


def require_grid(value,*,minimum,maximum,step,anchor=None):
    anchor=minimum if anchor is None else anchor
    low,_,_=exact_grid_parameters(minimum,step,origin=anchor)
    high,_,_=exact_grid_parameters(maximum,step,origin=anchor)
    v,_,_=exact_grid_parameters(value,step,origin=anchor)
    if low>high or not low<=v<=high:
        raise ValueError('Value outside grid bounds')
    anchored_grid_index(v,step,origin=anchor)
    return v


def grid_invalid_indices(values,*,minimum,maximum,step,anchor=None,limit=1000):
    from itertools import islice
    anchor=minimum if anchor is None else anchor
    if type(limit) is not int or not 1<=limit<=10000 or isinstance(values,(str,bytes,dict)):
        raise ValueError('Invalid inventory budget')
    low,_,_=exact_grid_parameters(minimum,step,origin=anchor)
    high,_,_=exact_grid_parameters(maximum,step,origin=anchor)
    if low>high:
        raise ValueError('Reversed interval')
    rows=tuple(islice(values,limit+1))
    if len(rows)>limit:
        raise ValueError('Grid inventory exceeds budget')
    invalid=[]
    for i,value in enumerate(rows):
        try:
            require_grid(value,minimum=low,maximum=high,step=step,anchor=anchor)
        except (ValueError,ArithmeticError,TypeError):
            invalid.append(i)
    return tuple(invalid)


# Restore the bounded batch APIs alongside the positional arithmetic APIs.
def _bounded(value):
    return Fraction(exact_grid_parameters(value,1)[0])

def _grid_bounds(minimum,maximum,step,anchor):
    lo,hi,stride=map(_bounded,(minimum,maximum,step))
    if lo>hi or stride<=0:raise ValueError("Invalid grid policy")
    origin=lo if anchor is None else _bounded(anchor)
    return origin,stride,-((origin-lo)//stride),(hi-origin)//stride

def on_grid(value,*,minimum,maximum,step,anchor=None):
    origin,stride,first,last=_grid_bounds(minimum,maximum,step,anchor)
    position=(_bounded(value)-origin)/stride
    return position.denominator==1 and first<=position<=last

def grid_first(**policy):
    o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    return o+a*s if a<=b else None

def grid_last(**policy):
    o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    return o+b*s if a<=b else None

def grid_contains_all(values,**policy):
    return not grid_invalid_indices(values,**policy)

def grid_valid_indices(values,**policy):
    if not isinstance(values,(tuple,list)) or len(values)>1000:raise ValueError('Invalid batch')
    bad=set(grid_invalid_indices(values,**policy))
    return tuple(i for i in range(len(values)) if i not in bad)

def grid_clamp_nearest(value,*,minimum,maximum,step,anchor=None,ties='lower'):
    o,s,a,b=_grid_bounds(minimum,maximum,step,anchor)
    if a>b: raise ValueError('Empty grid')
    v=Fraction(grid_nearest(value,anchor=minimum if anchor is None else anchor,step=step,ties=ties))
    return min(o+b*s,max(o+a*s,v))

def grid_position(value,**policy):
    v=Fraction(require_grid(value,**policy));o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    return int((v-o)/s)-a

def grid_at_position(position,**policy):
    o,s,a,b=_grid_bounds(policy['minimum'],policy['maximum'],policy['step'],policy.get('anchor'))
    if type(position) is not int or not 0<=position<=b-a: raise IndexError(position)
    return o+(a+position)*s

def grid_previous(value,**policy):
    i=grid_position(value,**policy)-1
    return grid_at_position(i,**policy) if i>=0 else None

def grid_batch_report(values,**policy):
    if not isinstance(values,(tuple,list)) or len(values)>1000:raise ValueError('Invalid batch')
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
    rows=tuple(Fraction(require_grid(v,**policy)) for v in values)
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
