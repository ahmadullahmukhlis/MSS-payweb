def round_ratio(numerator, denominator, *, mode="half_even"):
    """Round a signed integer ratio without floating-point arithmetic."""
    if type(numerator) is not int or type(denominator) is not int or denominator<=0:
        raise ValueError("Invalid ratio")
    if mode not in ("half_even","half_up","toward_zero"):
        raise ValueError("Invalid rounding mode")
    q,r=divmod(abs(numerator),denominator)
    if mode!="toward_zero" and (2*r>denominator or (2*r==denominator and (mode=="half_up" or q%2))):
        q+=1
    return -q if numerator<0 else q
