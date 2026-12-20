import re
def parse_port(value, *, allow_zero=False):
    if type(allow_zero) is not bool:raise ValueError('Invalid zero port policy')
    if isinstance(value,str) and re.fullmatch(r"[0-9]{1,5}",value): value=int(value)
    if type(value) is not int or not (0 if allow_zero else 1)<=value<=65535:
        raise ValueError("Invalid port")
    return value

def port_range(start,end,*,maximum_count=1024):
    first,last=parse_port(start),parse_port(end)
    if type(maximum_count) is not int or maximum_count<1 or first>last or last-first+1>maximum_count:
        raise ValueError("Invalid port range")
    return range(first,last+1)
