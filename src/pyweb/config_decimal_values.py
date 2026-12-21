from decimal import Decimal, InvalidOperation
def decimal_value(value, *, minimum=None, maximum=None):
    if isinstance(value,bool) or not isinstance(value,(str,int,Decimal)) or len(str(value))>128:
        raise ValueError("Invalid decimal")
    for bound in (minimum,maximum):
        if bound is not None and (isinstance(bound,bool) or not isinstance(bound,(int,Decimal)) or not Decimal(bound).is_finite()):
            raise ValueError("Invalid decimal bound")
    if minimum is not None and maximum is not None and minimum>maximum:
        raise ValueError("Reversed decimal bounds")
    try: result=Decimal(value)
    except InvalidOperation as e: raise ValueError("Invalid decimal") from e
    if not result.is_finite() or (minimum is not None and result<minimum) or (maximum is not None and result>maximum):
        raise ValueError("Decimal outside limits")
    return result


def bounded_decimal(value,*,minimum=None,maximum=None,max_digits=100):
    if type(max_digits) is not int or not 1<=max_digits<=256: raise ValueError('Invalid precision budget')
    d=decimal_value(value,minimum=minimum,maximum=maximum)
    if len(d.as_tuple().digits)>max_digits or abs(d.as_tuple().exponent)>max_digits: raise ValueError('Decimal precision exceeded')
    return d


def decimal_fixed(value,scale,*,rounding=None):
    from decimal import localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_DOWN,ROUND_UP,ROUND_FLOOR,ROUND_CEILING
    if type(scale) is not int or not 0<=scale<=100 or rounding not in (None,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_DOWN,ROUND_UP,ROUND_FLOOR,ROUND_CEILING): raise ValueError('Invalid decimal policy')
    d=bounded_decimal(value)
    n,q=d.as_integer_ratio()
    if rounding is None and n*10**scale%q: raise ValueError('Rounding required')
    with localcontext() as c:
        c.prec=400;c.Emax=999999;c.Emin=-999999;c.clear_traps()
        return d.quantize(Decimal((0,(1,),-scale)),rounding=rounding or ROUND_HALF_EVEN)


def decimal_config_text(value,scale,**options):
    return format(decimal_fixed(value,scale,**options),'f')


def decimal_config_units(value,scale,**options):
    n,q=decimal_fixed(value,scale,**options).as_integer_ratio()
    return n*10**scale//q


def decimal_from_units(value,scale):
    if type(value) is not int or abs(value)>=10**100 or type(scale) is not int or not 0<=scale<=100: raise ValueError('Invalid fixed units')
    return Decimal((int(value<0),tuple(map(int,str(abs(value)))),-scale))


def decimal_percentage(value):
    d=bounded_decimal(value,minimum=0,maximum=100)
    parts=d.as_tuple()
    return Decimal((parts.sign,parts.digits,parts.exponent-2))


def decimal_ratio(value,denominator):
    from fractions import Fraction
    a,b=map(bounded_decimal,(value,denominator))
    if not b: raise ValueError('Zero denominator')
    return Fraction(a)/Fraction(b)


def decimal_config_fields(values,schema):
    if not isinstance(values,dict) or not isinstance(schema,dict) or len(schema)>1000: raise ValueError('Invalid decimal schema')
    return {k:bounded_decimal(values[k],**policy) for k,policy in schema.items()}


def decimal_config_sum(values,scale):
    if not isinstance(values,(list,tuple)) or len(values)>1000: raise ValueError('Invalid decimal inventory')
    return decimal_from_units(sum(decimal_config_units(v,scale) for v in values),scale)


def decimal_step(value,step,*,anchor=0):
    from fractions import Fraction
    v,s,a=map(lambda x:Fraction(bounded_decimal(x)),(value,step,anchor))
    if s<=0: raise ValueError('Positive decimal step required')
    return (v-a)%s==0

def decimal_config_difference(left,right,scale):
    return decimal_from_units(decimal_config_units(left,scale)-decimal_config_units(right,scale),scale)

def decimal_config_product(value,factor,scale):
    if type(factor) is not int or abs(factor)>=10**100: raise ValueError('Invalid multiplier')
    return decimal_from_units(decimal_config_units(value,scale)*factor,scale)

def decimal_config_split(value,parts,scale):
    if type(parts) is not int or not 1<=parts<=1000: raise ValueError('Invalid parts')
    units=decimal_config_units(value,scale); q,rem=divmod(abs(units),parts);sign=-1 if units<0 else 1
    return tuple(decimal_from_units(sign*(q+(i<rem)),scale) for i in range(parts))

def decimal_config_min(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=1000: raise ValueError('Invalid inventory')
    return min(map(bounded_decimal,values))

def decimal_config_max(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=1000: raise ValueError('Invalid inventory')
    return max(map(bounded_decimal,values))

def decimal_config_clamp(value,minimum,maximum):
    v,lo,hi=map(bounded_decimal,(value,minimum,maximum))
    if lo>hi: raise ValueError('Reversed bounds')
    return min(hi,max(lo,v))

def decimal_config_mean_ratio(values):
    from fractions import Fraction
    if not isinstance(values,(tuple,list)) or not 1<=len(values)<=1000: raise ValueError('Invalid inventory')
    return sum(map(lambda v:Fraction(bounded_decimal(v)),values))/len(values)

def decimal_config_compare(left,right):
    a,b=map(bounded_decimal,(left,right))
    return int(a>b)-int(a<b)

def decimal_config_absolute(value):
    return bounded_decimal(value).copy_abs()

def decimal_config_require_scale(value,scale):
    d=bounded_decimal(value)
    if type(scale) is not int or not 0<=scale<=100 or d.as_tuple().exponent!=-scale: raise ValueError('Unexpected scale')
    return d
