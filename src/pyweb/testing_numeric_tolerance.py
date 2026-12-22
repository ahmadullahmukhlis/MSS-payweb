from math import isclose, isfinite

def _tol(value):
    if not isfinite(value) or value<0: raise ValueError('Invalid tolerance')
    return value

def assert_close(actual,expected,rel=1e-9,abs_tol=0):
    assert isfinite(actual) and isfinite(expected) and isclose(actual,expected,rel_tol=_tol(rel),abs_tol=_tol(abs_tol)), 'Values differ'


def assert_between(value,lower,upper):
    assert isfinite(value) and lower<=value<=upper, 'Outside bounds'


def assert_finite(values):
    assert all(isfinite(v) for v in values), 'Nonfinite value'


def assert_monotonic(values,strict=False):
    v=list(values)
    assert all(a<b if strict else a<=b for a,b in zip(v,v[1:])), 'Not monotonic'


def assert_nonincreasing(values):
    v=list(values)
    assert all(a>=b for a,b in zip(v,v[1:])), 'Not nonincreasing'


def assert_vector_close(actual,expected,rel=1e-9,abs_tol=0):
    for a,b in zip(actual,expected,strict=True): assert_close(a,b,rel,abs_tol)


def assert_sum_close(values,expected,abs_tol=1e-9):
    from math import fsum
    assert_close(fsum(values),expected,0,abs_tol)


def assert_probability(value):
    assert_between(value,0,1)


def assert_probability_distribution(values,abs_tol=1e-9):
    values=list(values)
    for value in values: assert_probability(value)
    assert_sum_close(values,1,abs_tol)


def assert_percentage(value):
    assert_between(value,0,100)
