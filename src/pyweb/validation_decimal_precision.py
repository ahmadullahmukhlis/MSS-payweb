from decimal import Decimal, InvalidOperation
def valid_precision(value, *, precision, scale):
    if type(precision) is not int or type(scale) is not int or not 0<=scale<=precision<=100 or precision==0:
        raise ValueError("Invalid precision")
    if isinstance(value,bool) or not isinstance(value,(str,int,Decimal)) or len(str(value))>256: return False
    try: d=Decimal(value)
    except InvalidOperation: return False
    if not d.is_finite(): return False
    _,digits,exponent=d.as_tuple()
    fractional=max(0,-exponent)
    integer=0 if d.is_zero() else max(0,len(digits)+exponent)
    return fractional<=scale and integer<=precision-scale

def _precision_policy(precision,scale):
    if type(precision) is not int or type(scale) is not int or not 1<=precision<=100 or not 0<=scale<=precision:
        raise ValueError("Invalid precision policy")


def _bounded_decimal(value):
    if isinstance(value,bool) or not isinstance(value,(str,int,Decimal)):
        raise ValueError("Expected exact decimal")
    if isinstance(value,str) and len(value)>256:
        raise ValueError("Decimal exceeds budget")
    try:
        d=Decimal(value)
    except (InvalidOperation,ValueError,TypeError) as exc:
        raise ValueError("Invalid decimal") from exc
    if not d.is_finite() or len(d.as_tuple().digits)>256 or abs(d.as_tuple().exponent)>256:
        raise ValueError("Decimal exceeds budget")
    return d


def require_precision(value,*,precision,scale):
    _precision_policy(precision,scale)
    d=_bounded_decimal(value)
    if not valid_precision(d,precision=precision,scale=scale):
        raise ValueError("Decimal outside precision")
    return d


def precision_bounds(*,precision,scale):
    _precision_policy(precision,scale)
    maximum=Decimal((0,(9,)*precision,-scale))
    return maximum.copy_negate(),maximum


def precision_report(value,*,precision,scale):
    _precision_policy(precision,scale)
    d=_bounded_decimal(value)
    _,digits,exponent=d.as_tuple()
    return {"integer_digits":0 if d.is_zero() else max(0,len(digits)+exponent),
            "fractional_digits":max(0,-exponent),
            "valid":valid_precision(d,precision=precision,scale=scale)}


def quantize_precision(value,*,precision,scale,rounding=None):
    from decimal import localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_DOWN,ROUND_UP,ROUND_FLOOR,ROUND_CEILING
    _precision_policy(precision,scale)
    d=_bounded_decimal(value)
    if rounding is not None and rounding not in (ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_DOWN,ROUND_UP,ROUND_FLOOR,ROUND_CEILING):
        raise ValueError("Unsupported rounding")
    if rounding is None:
        numerator,denominator=d.as_integer_ratio()
        if numerator*10**scale%denominator:
            raise ValueError("Rounding would lose precision")
    with localcontext() as context:
        context.prec=600
        context.Emax=999999
        context.Emin=-999999
        context.clear_traps()
        result=d.quantize(Decimal((0,(1,),-scale)),rounding=rounding or ROUND_HALF_EVEN)
    return require_precision(result,precision=precision,scale=scale)


def format_fixed(value,*,precision,scale,rounding=None):
    return format(quantize_precision(value,precision=precision,scale=scale,rounding=rounding),"f")


def to_minor_units(value,*,precision,scale,rounding=None):
    d=quantize_precision(value,precision=precision,scale=scale,rounding=rounding)
    numerator,denominator=d.as_integer_ratio()
    return numerator*10**scale//denominator


def from_minor_units(value,*,precision,scale):
    _precision_policy(precision,scale)
    if type(value) is not int or abs(value)>=10**precision:
        raise ValueError("Minor units exceed precision")
    digits=tuple(int(c) for c in str(abs(value)))
    return Decimal((int(value<0),digits,-scale))


def compare_fixed(left,right,*,precision,scale):
    a=quantize_precision(left,precision=precision,scale=scale)
    b=quantize_precision(right,precision=precision,scale=scale)
    return (a>b)-(a<b)


def precision_batch(values,*,precision,scale,rounding=None,maximum=1000):
    _precision_policy(precision,scale)
    if type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(values,(list,tuple)) or len(values)>maximum:
        raise ValueError("Invalid decimal batch")
    return tuple(quantize_precision(v,precision=precision,scale=scale,rounding=rounding) for v in values)


def sum_fixed(values,*,precision,scale):
    _precision_policy(precision,scale)
    total=sum(to_minor_units(v,precision=precision,scale=scale) for v in precision_batch(values,precision=precision,scale=scale))
    return from_minor_units(total,precision=precision,scale=scale)
