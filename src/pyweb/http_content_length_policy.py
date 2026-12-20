def content_length(values, *, maximum=10485760):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid maximum")
    values=list(values)
    if not values: return None
    if len(values)!=1: raise ValueError("Ambiguous content length")
    value=values[0]
    if not isinstance(value,str) or not value.isascii() or not value.isdecimal() or len(value)>20:
        raise ValueError("Invalid content length")
    number=int(value)
    if number>maximum: raise ValueError("Content too large")
    return number
