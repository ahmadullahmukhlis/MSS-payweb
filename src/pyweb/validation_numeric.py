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
def even(value):return integral(value) and number(value)%2==0
def odd(value):return integral(value) and number(value)%2!=0
def multiple_of(value,step):
    d=number(step)
    if d<=0:raise ValueError("Invalid step")
    return number(value)%d==0
def greater_than(value,bound):return number(value)>number(bound)
def less_than(value,bound):return number(value)<number(bound)
def in_interval(value,lower,upper):
    a,b=number(lower),number(upper)
    if a>b:raise ValueError("Invalid interval")
    return a<=number(value)<=b
def decimal_places(value,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid precision")
    return max(0,-number(value).as_tuple().exponent)<=maximum
