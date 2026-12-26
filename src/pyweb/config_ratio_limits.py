"""Exact integer ratio policies for capacity and utilization settings."""
from fractions import Fraction
def ratio_value(numerator,denominator):
    if any(type(v) is not int or not 0<=v<=2**63-1 for v in (numerator,denominator)) or not denominator: raise ValueError("Invalid ratio")
    return Fraction(numerator,denominator)
def ratio_at_most(n,d,limit_n,limit_d): return ratio_value(n,d)<=ratio_value(limit_n,limit_d)
def ratio_at_least(n,d,limit_n,limit_d): return ratio_value(n,d)>=ratio_value(limit_n,limit_d)
def ratio_floor(n,d,amount):
    if type(amount) is not int or not 0<=amount<=2**63-1: raise ValueError("Invalid amount")
    return int(ratio_value(n,d)*amount)
def ratio_ceil(n,d,amount):
    if type(amount) is not int or not 0<=amount<=2**63-1: raise ValueError("Invalid amount")
    v=ratio_value(n,d)*amount
    return -(-v.numerator//v.denominator)
def ratio_complement(n,d):
    v=ratio_value(n,d)
    if v>1: raise ValueError("Ratio exceeds one")
    return 1-v
def ratio_basis_points(n,d): return ratio_floor(n,d,10000)
def ratio_compare(a,b,c,d):
    x,y=ratio_value(a,b),ratio_value(c,d)
    return (x>y)-(x<y)
def ratio_capacity(n,d,total): return ratio_floor(n,d,total)
def ratio_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid settings")
    return {k:ratio_value(*v) for k,v in values.items()}
