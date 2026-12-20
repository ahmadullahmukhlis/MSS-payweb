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
