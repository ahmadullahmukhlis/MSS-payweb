"""Exact bounded percentage configuration, without binary float rounding."""
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import re

def percentage(value):
    if type(value) is int: result=Decimal(value)
    elif isinstance(value,Decimal): result=value
    elif isinstance(value,str) and re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?%?",value):
        result=Decimal(value.rstrip("%"))
    else: raise ValueError("Invalid percentage")
    if not result.is_finite() or not 0<=result<=100 or result.as_tuple().exponent < -2:
        raise ValueError("Percentage outside precision or bounds")
    return result

def basis_points(value):
    return int(percentage(value)*100)

def from_basis_points(value):
    if type(value) is not int or not 0<=value<=10000: raise ValueError("Invalid basis points")
    return Decimal(value).scaleb(-2)

def percentage_ratio(value):
    return Fraction(basis_points(value),10000)

def complement(value):
    return from_basis_points(10000-basis_points(value))

def percentage_of(amount,value):
    if type(amount) is not int or abs(amount)>2**63-1: raise ValueError("Invalid amount")
    return amount*percentage_ratio(value)

def percentage_between(value,minimum,maximum):
    low,high=percentage(minimum),percentage(maximum)
    if low>high: raise ValueError("Reversed bounds")
    return low<=percentage(value)<=high

def percentage_sum(values):
    from itertools import islice
    rows=tuple(islice(values,1001))
    if len(rows)>1000: raise ValueError("Too many values")
    return from_basis_points(sum(map(basis_points,rows)))

def format_percentage(value):
    return f"{percentage(value):.2f}%"

def percentage_difference(left,right):
    return basis_points(left)-basis_points(right)
