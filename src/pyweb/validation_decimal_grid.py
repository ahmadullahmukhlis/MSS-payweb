from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN

def _values(value, step):
    value, step = Decimal(str(value)), Decimal(str(step))
    if not value.is_finite() or not step.is_finite() or step <= 0:
        raise ValueError('Expected finite value and positive step')
    return value, step

def grid_floor(value,step):
    v,s=_values(value,step)
    return (v/s).to_integral_value(rounding=ROUND_FLOOR)*s


def grid_ceiling(value,step):
    v,s=_values(value,step)
    return (v/s).to_integral_value(rounding=ROUND_CEILING)*s


def grid_nearest(value,step):
    v,s=_values(value,step)
    return (v/s).to_integral_value(rounding=ROUND_HALF_EVEN)*s


def grid_aligned(value,step):
    v,s=_values(value,step)
    return v%s==0


def grid_remainder(value,step):
    v,s=_values(value,step)
    return v-grid_floor(v,s)


def grid_distance(value,step):
    v,s=_values(value,step)
    return abs(v-grid_nearest(v,s))


def grid_index(value,step):
    v,s=_values(value,step)
    if not grid_aligned(v,s): raise ValueError('Value off grid')
    return int(v/s)


def grid_value(index,step):
    if type(index) is not int: raise TypeError('Expected integer index')
    _,s=_values(0,step)
    return index*s


def grid_bounds(value,step):
    return grid_floor(value,step),grid_ceiling(value,step)


def grid_next(value,step):
    v,s=_values(value,step)
    return grid_floor(v,s)+s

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
