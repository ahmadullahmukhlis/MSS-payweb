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
