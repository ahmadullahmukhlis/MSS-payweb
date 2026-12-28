from math import isclose, isfinite

def _tol(value):
    if not isfinite(value) or value<0: raise ValueError('Invalid tolerance')
    return value

def assert_close(actual,expected,rel=1e-9,abs_tol=0):
    if not (isfinite(actual) and isfinite(expected) and isclose(actual,expected,rel_tol=_tol(rel),abs_tol=_tol(abs_tol))): raise AssertionError('Values differ')


def assert_between(value,lower,upper):
    if not (isfinite(value) and lower<=value<=upper): raise AssertionError('Outside bounds')


def assert_finite(values):
    if not (all(isfinite(v) for v in values)): raise AssertionError('Nonfinite value')


def assert_monotonic(values,strict=False):
    v=list(values)
    if not (all(a<b if strict else a<=b for a,b in zip(v,v[1:]))): raise AssertionError('Not monotonic')


def assert_nonincreasing(values):
    v=list(values)
    if not (all(a>=b for a,b in zip(v,v[1:]))): raise AssertionError('Not nonincreasing')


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

def assert_strict_increasing(values):
    from itertools import pairwise
    for a,b in pairwise(values):
        if not isfinite(a) or not isfinite(b) or not a<b: raise AssertionError("Expected strictly increasing values")

def assert_matrix_close(actual,expected,*,rel=1e-9,abs_tol=0):
    for a,b in zip(actual,expected,strict=True):
        assert_vector_close(a,b,rel=rel,abs_tol=abs_tol)

def assert_mean_close(values,expected,*,abs_tol=1e-9):
    from statistics import mean
    assert_close(mean(values),expected,rel=0,abs_tol=abs_tol)

def assert_variance_close(values,expected,*,abs_tol=1e-9):
    from statistics import pvariance
    assert_close(pvariance(values),expected,rel=0,abs_tol=abs_tol)

def assert_ratio_close(numerator,denominator,expected,*,abs_tol=1e-9):
    if not isfinite(numerator) or not isfinite(denominator) or not denominator: raise AssertionError("Invalid ratio")
    assert_close(numerator/denominator,expected,rel=0,abs_tol=abs_tol)

def assert_relative_change(before,after,expected,*,abs_tol=1e-9):
    if not isfinite(before) or not isfinite(after) or not before: raise AssertionError("Invalid baseline")
    assert_close((after-before)/abs(before),expected,rel=0,abs_tol=abs_tol)

def assert_l2_norm(values,expected=1,*,abs_tol=1e-9):
    from math import hypot
    rows=tuple(values)
    assert_finite(rows)
    assert_close(hypot(*rows),expected,rel=0,abs_tol=abs_tol)

def assert_absolute_errors(actual,expected,*,maximum):
    maximum=_tol(maximum)
    for a,b in zip(actual,expected,strict=True):
        if not isfinite(a) or not isfinite(b) or abs(a-b)>maximum: raise AssertionError("Absolute error exceeds limit")

def assert_decimal_exact(actual,expected):
    from decimal import Decimal
    a,b=Decimal(str(actual)),Decimal(str(expected))
    if not a.is_finite() or not b.is_finite() or a!=b: raise AssertionError("Exact decimal values differ")

def assert_decimal_scale(value,places):
    from decimal import Decimal
    if type(places) is not int or not 0<=places<=100: raise ValueError("Invalid scale")
    number=Decimal(str(value))
    if not number.is_finite() or number.as_tuple().exponent!=-places: raise AssertionError("Decimal scale differs")
