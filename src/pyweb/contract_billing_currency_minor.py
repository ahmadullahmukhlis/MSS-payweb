from decimal import Decimal, InvalidOperation
import re

def _scale(scale):
    if type(scale) is not int or not 0<=scale<=8:
        raise ValueError("Invalid currency scale")
    return 10**scale

def parse_minor(value,scale):
    factor=_scale(scale)
    if not isinstance(value,str) or len(value)>64 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?",value):
        raise ValueError("Invalid amount")
    sign=-1 if value.startswith("-") else 1
    whole,_,fraction=value.lstrip("-").partition(".")
    if len(fraction)>scale and any(c!="0" for c in fraction[scale:]):
        raise ValueError("Fractional minor unit")
    return sign*(int(whole)*factor+int(fraction[:scale].ljust(scale,"0") or "0"))

def format_minor(amount,scale):
    factor=_scale(scale)
    if type(amount) is not int:
        raise ValueError("Invalid minor amount")
    whole,fraction=divmod(abs(amount),factor)
    return ("-" if amount<0 else "")+str(whole)+(f".{fraction:0{scale}d}" if scale else "")

def rescale_minor(amount,source,target):
    a,b=_scale(source),_scale(target)
    if type(amount) is not int:
        raise ValueError("Invalid amount")
    q,r=divmod(amount*b,a)
    if r:
        raise ValueError("Precision loss")
    return q

def canonical_amount(value,scale):
    return format_minor(parse_minor(value,scale),scale)

def sum_minor(values,scale):
    _scale(scale)
    return sum(parse_minor(v,scale) for v in values)
