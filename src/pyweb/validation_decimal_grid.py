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
