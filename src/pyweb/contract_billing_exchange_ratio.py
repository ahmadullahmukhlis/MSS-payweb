def _ratio(amount,numerator,denominator):
    if any(type(x) is not int for x in (amount,numerator,denominator)) or not 0<=amount<2**63 or not 1<=numerator<2**63 or not 1<=denominator<2**63:
        raise ValueError("Invalid conversion")
    return divmod(amount*numerator,denominator)
def convert_floor(amount,numerator,denominator):
    return _ratio(amount,numerator,denominator)[0]
def convert_ceil(amount,numerator,denominator):
    q,r=_ratio(amount,numerator,denominator)
    return q+bool(r)
def convert_half_even(amount,numerator,denominator):
    q,r=_ratio(amount,numerator,denominator)
    return q+int(2*r>denominator or (2*r==denominator and q%2==1))
def conversion_exact(amount,numerator,denominator):
    return _ratio(amount,numerator,denominator)[1]==0
def conversion_remainder(amount,numerator,denominator):
    return _ratio(amount,numerator,denominator)[1]
