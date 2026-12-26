"""Exact byte-rate configuration for bandwidth limits."""
from fractions import Fraction
from .config_byte_quantities import byte_quantity
from .config_duration_values import parse_duration
def byte_rate(value):
    if type(value) is int:
        return Fraction(byte_quantity(value))
    if not isinstance(value,str) or len(value)>80 or value.count("/")!=1:
        raise ValueError("Expected quantity/duration")
    amount,period=value.split("/")
    seconds=parse_duration(period)
    if not seconds: raise ValueError("Positive duration required")
    return Fraction(byte_quantity(amount),seconds)
def rate_bounds(value,minimum,maximum):
    n,lo,hi=map(byte_rate,(value,minimum,maximum))
    if not lo<=n<=hi: raise ValueError("Rate outside bounds")
    return n
def rate_capacity(value,duration):
    return byte_rate(value)*parse_duration(duration)
def rate_whole_capacity(value,duration):
    return byte_quantity(int(rate_capacity(value,duration)))
def rate_eta(value,amount):
    rate=byte_rate(value)
    if not rate: raise ValueError("Positive rate required")
    duration=Fraction(byte_quantity(amount),1)/rate
    return -(-duration.numerator//duration.denominator)
def rate_compare(left,right):
    a,b=map(byte_rate,(left,right))
    return (a>b)-(a<b)
def rate_ratio(left,right):
    a,b=map(byte_rate,(left,right))
    if not b: raise ValueError("Zero reference rate")
    return a/b
def rate_sum(values):
    from itertools import islice
    rows=tuple(islice(values,1001))
    if len(rows)>1000: raise ValueError("Rate count exceeded")
    return sum(map(byte_rate,rows),Fraction(0))
def rate_minimum(values):
    from itertools import islice
    rows=tuple(islice(values,1001))
    if not 1<=len(rows)<=1000: raise ValueError("Invalid rate count")
    return min(map(byte_rate,rows))
def rate_admits(value,amount,duration):
    return byte_quantity(amount)<=rate_capacity(value,duration)
