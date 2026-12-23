"""Parse exact localized decimal text without locale-global state."""
import re
from decimal import Decimal
from .locale_formatting import local_digits


def parse_local_decimal(value, *, system="latn", separator=".", group=",",
                        max_digits=64, max_places=12):
    if type(max_digits) is not int or not 1 <= max_digits <= 256:
        raise ValueError("Invalid digit limit")
    if type(max_places) is not int or not 0 <= max_places <= max_digits:
        raise ValueError("Invalid scale limit")
    if (not isinstance(separator, str) or not isinstance(group, str)
            or len(separator) != 1 or len(group) != 1 or separator == group
            or any(c.isalnum() or c in "+-" or c.isspace() for c in (separator, group))):
        raise ValueError("Invalid separators")
    digits = local_digits("0123456789", system)
    if not isinstance(value, str) or len(value) > max_digits * 2 + 2:
        raise ValueError("Invalid decimal input")
    chars = re.escape(digits)
    decimal = re.escape(separator)
    grouping = re.escape(group)
    pattern = rf"[+-]?(?:[{chars}]+|[{chars}]{{1,3}}(?:{grouping}[{chars}]{{3}})+)(?:{decimal}[{chars}]+)?"
    if re.fullmatch(pattern, value) is None:
        raise ValueError("Invalid localized number")
    normalized = value.translate(str.maketrans(digits, "0123456789")).replace(group, "").replace(separator, ".")
    integer, _, fraction = normalized.lstrip("+-").partition(".")
    if len(integer) + len(fraction) > max_digits or len(fraction) > max_places:
        raise ValueError("Decimal precision exceeded")
    return Decimal(normalized)

def local_decimal_range(value,minimum,maximum,**options):
    from decimal import InvalidOperation
    try: lo,hi=Decimal(str(minimum)),Decimal(str(maximum))
    except InvalidOperation: raise ValueError("Invalid bounds") from None
    if not lo.is_finite() or not hi.is_finite() or lo>hi: raise ValueError("Invalid bounds")
    number=parse_local_decimal(value,**options)
    if not lo<=number<=hi: raise ValueError("Decimal outside range")
    return number

def local_decimal_minor(value,*,digits=2,**options):
    from decimal import localcontext
    if type(digits) is not int or not 0<=digits<=12: raise ValueError("Invalid minor-unit scale")
    number=parse_local_decimal(value,**options)
    with localcontext() as ctx:
        ctx.prec=300
        scaled=number.scaleb(digits)
        if scaled!=scaled.to_integral_value() or abs(scaled)>10**18: raise ValueError("Minor units outside contract")
        return int(scaled)

def local_decimal_integer(value,**options):
    return local_decimal_minor(value,digits=0,**options)

def local_decimal_optional(value,*,default=None,**options):
    if value is None or value=="": return default
    return parse_local_decimal(value,**options)

def local_decimal_batch(values,*,maximum=100,**options):
    from itertools import islice
    if isinstance(values,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError("Batch exceeds budget")
    return tuple(parse_local_decimal(v,**options) for v in rows)

def local_decimal_total(values,**options):
    from decimal import localcontext
    rows=local_decimal_batch(values,**options)
    with localcontext() as ctx:
        ctx.prec=300
        return sum(rows,Decimal(0))

def local_decimal_fields(data,fields,*,required=(),**options):
    from collections.abc import Mapping
    if not isinstance(data,Mapping) or not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or len(set(fields))!=len(fields) or not set(required)<=set(fields) or not set(required)<=data.keys() or not data.keys()<=set(fields): raise ValueError("Invalid fields")
    return {k:parse_local_decimal(v,**options) for k,v in data.items()}

def local_decimal_field_ranges(data,ranges,**options):
    if not isinstance(ranges,dict) or not 1<=len(ranges)<=100 or data.keys()!=ranges.keys(): raise ValueError("Invalid field ranges")
    return {k:local_decimal_range(data[k],*bounds,**options) for k,bounds in ranges.items()}

def local_decimal_canonical(value,**options):
    number=parse_local_decimal(value,**options)
    return format(number,"f")

def local_decimal_compare(a,b,**options):
    x,y=(parse_local_decimal(v,**options) for v in (a,b))
    return (x>y)-(x<y)
