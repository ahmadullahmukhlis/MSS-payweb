from decimal import Decimal, InvalidOperation
def number(value):
    if isinstance(value,(bool,float)):raise ValueError("Expected exact number")
    try:d=Decimal(value)
    except (InvalidOperation,TypeError,ValueError) as exc:raise ValueError("Invalid number") from exc
    if not d.is_finite():raise ValueError("Nonfinite number")
    return d
def positive(value):return number(value)>0
def negative(value):return number(value)<0
def nonnegative(value):return number(value)>=0
def integral(value):
    d=number(value);return d==d.to_integral_value()
def _divisible(value,step):
    a=number(value);b=number(step)
    if b<=0:raise ValueError("Invalid step")
    # Bound exact integer conversion before constructing ratios.
    if any(len(d.as_tuple().digits)>10000 or abs(d.as_tuple().exponent)>10000 for d in (a,b)):
        raise ValueError("Exact number exceeds divisibility budget")
    an,ad=a.as_integer_ratio();bn,bd=b.as_integer_ratio()
    return (an*bd)%(bn*ad)==0
def even(value):return integral(value) and _divisible(value,2)
def odd(value):return integral(value) and not _divisible(value,2)
def multiple_of(value,step):return _divisible(value,step)
def greater_than(value,bound):return number(value)>number(bound)
def less_than(value,bound):return number(value)<number(bound)
def in_interval(value,lower,upper):
    a,b=number(lower),number(upper)
    if a>b:raise ValueError("Invalid interval")
    return a<=number(value)<=b
def decimal_places(value,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid precision")
    return max(0,-number(value).as_tuple().exponent)<=maximum

def nonzero(value):return number(value)!=0

def nonpositive(value):return number(value)<=0

def at_least(value,bound):return number(value)>=number(bound)

def at_most(value,bound):return number(value)<=number(bound)

def exclusive_interval(value,lower,upper):
    a,b=number(lower),number(upper)
    if a>=b:raise ValueError("Invalid interval")
    return a<number(value)<b

def _bounded_fraction(value):
    from fractions import Fraction
    d=number(value)
    if len(d.as_tuple().digits)>10000 or abs(d.as_tuple().exponent)>10000:
        raise ValueError("Exact number exceeds arithmetic budget")
    return Fraction(d)

def within_tolerance(value,reference,tolerance):
    t=_bounded_fraction(tolerance)
    if t<0:raise ValueError("Invalid tolerance")
    return abs(_bounded_fraction(value)-_bounded_fraction(reference))<=t

def step_from(value,origin,step):
    s=_bounded_fraction(step)
    if s<=0:raise ValueError("Invalid step")
    return ((_bounded_fraction(value)-_bounded_fraction(origin))/s).denominator==1

def significant_digits(value,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid precision")
    digits=number(value).as_tuple().digits
    return len(digits)<=maximum

def integer_between(value,lower,upper):
    if type(lower) is not int or type(upper) is not int or lower>upper:raise ValueError("Invalid integer bounds")
    d=number(value)
    return d==d.to_integral_value() and lower<=d<=upper

def exact_scale(value,places):
    if type(places) is not int or places<0:raise ValueError("Invalid scale")
    return max(0,-number(value).as_tuple().exponent)==places

def equal_to(value,reference):
    return number(value)==number(reference)

def not_equal_to(value,reference):
    return number(value)!=number(reference)

def half_open_interval(value,lower,upper,*,include_lower=True):
    if type(include_lower) is not bool: raise ValueError('Expected boolean')
    a,b,x=number(lower),number(upper),number(value)
    if a>=b: raise ValueError('Invalid interval')
    return a<=x<b if include_lower else a<x<=b

def one_of_numbers(value,choices):
    if not isinstance(choices,(tuple,list)) or not 1<=len(choices)<=1000: raise ValueError('Invalid choices')
    x=number(value)
    return x in tuple(map(number,choices))

def not_one_of_numbers(value,choices):
    return not one_of_numbers(value,choices)

def absolute_at_most(value,bound):
    b=number(bound)
    if b<0: raise ValueError('Invalid magnitude')
    return number(value).copy_abs()<=b

def absolute_at_least(value,bound):
    b=number(bound)
    if b<0: raise ValueError('Invalid magnitude')
    return number(value).copy_abs()>=b

def same_sign(left,right):
    a,b=number(left),number(right)
    return (a>0 and b>0) or (a<0 and b<0) or (a==0 and b==0)

def precision_and_scale(value,precision,scale):
    if type(precision) is not int or type(scale) is not int or not 0<=scale<=precision<=10000 or precision==0: raise ValueError('Invalid precision or scale')
    d=number(value)
    if not decimal_places(d,scale): return False
    return d==0 or d.adjusted()<precision-scale

def bounded_exact_number(value,*,maximum_digits=1000,maximum_exponent=1000):
    if type(maximum_digits) is not int or type(maximum_exponent) is not int or not 1<=maximum_digits<=10000 or not 0<=maximum_exponent<=10000: raise ValueError('Invalid numeric budget')
    d=number(value)
    if len(d.as_tuple().digits)>maximum_digits or abs(d.as_tuple().exponent)>maximum_exponent: raise ValueError('Numeric budget exceeded')
    return d


def decimal_digit_count(value):
    return len(bounded_exact_number(value).as_tuple().digits)

def whole_digit_count(value):
    d=bounded_exact_number(value)
    return max(1,d.adjusted()+1) if d else 1

def integer_multiple_between(value,step,lower,upper):
    return integral(value) and in_interval(value,lower,upper) and multiple_of(value,step)

def decimal_grid_contains(value,origin,step,lower,upper):
    from fractions import Fraction
    x,o,s,a,b=map(bounded_exact_number,(value,origin,step,lower,upper))
    if s<=0 or a>b: raise ValueError("Invalid numeric grid")
    return a<=x<=b and ((Fraction(x)-Fraction(o))/Fraction(s)).denominator==1

def ratio_between(numerator,denominator,lower,upper):
    from fractions import Fraction
    n,d,a,b=map(bounded_exact_number,(numerator,denominator,lower,upper))
    if not d or a>b: raise ValueError("Invalid ratio interval")
    return Fraction(a)<=Fraction(n)/Fraction(d)<=Fraction(b)

def exact_sum_between(values,lower,upper,*,maximum=1000):
    from itertools import islice
    from fractions import Fraction
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid item budget")
    items=tuple(islice(values,maximum+1))
    if len(items)>maximum: raise ValueError("Numeric budget exceeded")
    a,b=map(bounded_exact_number,(lower,upper))
    if a>b: raise ValueError("Invalid interval")
    total=sum((Fraction(bounded_exact_number(v)) for v in items),Fraction(0))
    return Fraction(a)<=total<=Fraction(b)

def exact_difference_between(left,right,lower,upper):
    from fractions import Fraction
    a,b,l,h=map(bounded_exact_number,(left,right,lower,upper))
    if l>h: raise ValueError("Invalid interval")
    return Fraction(l)<=Fraction(a)-Fraction(b)<=Fraction(h)

def exact_product_between(left,right,lower,upper):
    from fractions import Fraction
    a,b,l,h=map(bounded_exact_number,(left,right,lower,upper))
    if l>h: raise ValueError("Invalid interval")
    return Fraction(l)<=Fraction(a)*Fraction(b)<=Fraction(h)

def relative_error_within(value,reference,tolerance):
    from fractions import Fraction
    x,r,t=map(Fraction,map(bounded_exact_number,(value,reference,tolerance)))
    if t<0 or not r: raise ValueError("Invalid relative error reference")
    return abs(x-r)<=abs(r)*t

def monotonic_numbers(values,*,strict=False,descending=False,maximum=1000):
    from itertools import islice,pairwise
    if type(strict) is not bool or type(descending) is not bool or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid monotonic policy")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum: raise ValueError("Numeric budget exceeded")
    numbers=tuple(map(bounded_exact_number,rows))
    if descending: return all(a>b if strict else a>=b for a,b in pairwise(numbers))
    return all(a<b if strict else a<=b for a,b in pairwise(numbers))
