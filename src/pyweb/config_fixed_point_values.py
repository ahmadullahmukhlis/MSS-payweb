"""Exact fixed-point decimal configuration represented by integer units."""
import re
from decimal import Decimal
class FixedPoint:
    def __init__(self,places):
        if type(places) is not int or not 0<=places<=9: raise ValueError("Invalid precision")
        self.places=places;self.scale=10**places
    def units(self,value):
        if type(value) is int and abs(value)<=10**12: return value*self.scale
        if not isinstance(value,str) or not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,9})?",value): raise ValueError("Invalid fixed-point value")
        sign=-1 if value.startswith("-") else 1
        whole,_,fraction=value.lstrip("-").partition(".")
        if len(fraction)>self.places: raise ValueError("Precision exceeded")
        return sign*(int(whole)*self.scale+int(fraction.ljust(self.places,"0") or "0"))
    def value(self,units):
        if type(units) is not int or abs(units)>10**24: raise ValueError("Invalid units")
        return Decimal(f"{units}e-{self.places}")
    def format(self,value): return format(self.value(self.units(value)),f".{self.places}f")
    def add(self,left,right): return self.value(self.units(left)+self.units(right))
    def subtract(self,left,right): return self.value(self.units(left)-self.units(right))
    def compare(self,left,right):
        a,b=map(self.units,(left,right));return (a>b)-(a<b)
    def bounds(self,value,minimum,maximum):
        n,a,b=map(self.units,(value,minimum,maximum))
        if not a<=n<=b: raise ValueError("Value outside bounds")
        return self.value(n)
    def clamp(self,value,minimum,maximum):
        n,a,b=map(self.units,(value,minimum,maximum))
        if a>b: raise ValueError("Reversed bounds")
        return self.value(min(b,max(a,n)))
    def sum(self,values):
        from itertools import islice
        rows=tuple(islice(values,1001))
        if len(rows)>1000: raise ValueError("Input budget exceeded")
        return self.value(sum(map(self.units,rows)))
    def fields(self,values):
        if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
        return {k:self.value(self.units(v)) for k,v in values.items()}
