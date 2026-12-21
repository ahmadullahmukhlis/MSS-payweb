import re
def duration_seconds(value):
    if type(value) is int and 0<=value<=31536000: return value
    if not isinstance(value,str): raise ValueError("Invalid duration")
    m=re.fullmatch(r"([0-9]{1,8})(s|m|h|d)",value)
    if not m: raise ValueError("Invalid duration")
    result=int(m[1])*{"s":1,"m":60,"h":3600,"d":86400}[m[2]]
    if result>31536000: raise ValueError("Duration exceeds limit")
    return result


def compound_duration_seconds(value):
    """Parse descending unique units, for example 1d2h30m, with the existing annual cap."""
    if not isinstance(value,str) or not 1<=len(value)<=48:
        raise ValueError("Invalid compound duration")
    if not re.fullmatch(r"(?:[0-9]{1,8}d)?(?:[0-9]{1,8}h)?(?:[0-9]{1,8}m)?(?:[0-9]{1,8}s)?",value):
        raise ValueError("Invalid compound duration")
    total=sum(int(number)*{"d":86400,"h":3600,"m":60,"s":1}[unit] for number,unit in re.findall(r"([0-9]+)([dhms])",value))
    return duration_seconds(total)


def parse_duration(value):
    return compound_duration_seconds(value) if isinstance(value,str) else duration_seconds(value)


def duration_range(value,*,minimum=0,maximum=31536000):
    lo,hi=map(parse_duration,(minimum,maximum))
    if lo>hi: raise ValueError('Reversed duration bounds')
    result=parse_duration(value)
    if not lo<=result<=hi: raise ValueError('Duration outside bounds')
    return result


def format_duration(value):
    seconds=parse_duration(value);parts=[]
    for unit,size in (('d',86400),('h',3600),('m',60),('s',1)):
        n,seconds=divmod(seconds,size)
        if n: parts.append(f'{n}{unit}')
    return ''.join(parts) or '0s'


def duration_delta(value):
    from datetime import timedelta
    return timedelta(seconds=parse_duration(value))


def duration_from_delta(value):
    from datetime import timedelta
    if not isinstance(value,timedelta) or value.microseconds: raise ValueError('Expected whole-second timedelta')
    return duration_seconds(value.days*86400+value.seconds)


def duration_fields(values,fields):
    from collections.abc import Mapping
    if not isinstance(values,Mapping) or not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid duration fields')
    return {k:parse_duration(values[k]) for k in fields}


def duration_sum(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected durations')
    rows=tuple(islice(values,1001))
    if len(rows)>1000: raise ValueError('Duration budget exceeded')
    return duration_seconds(sum(map(parse_duration,rows)))


def duration_multiple(value,interval):
    seconds,step=map(parse_duration,(value,interval))
    if step==0: raise ValueError('Positive interval required')
    return seconds%step==0


def duration_ceil(value,interval):
    seconds,step=map(parse_duration,(value,interval))
    if step==0: raise ValueError('Positive interval required')
    return duration_seconds(-(-seconds//step)*step)


def duration_deadline(start,value):
    from datetime import datetime,timezone
    if not isinstance(start,datetime) or start.utcoffset() is None: raise ValueError('Aware start required')
    return start.astimezone(timezone.utc)+duration_delta(value)

def duration_floor(value,interval):
    seconds,step=map(parse_duration,(value,interval))
    if not step: raise ValueError('Positive interval required')
    return seconds//step*step

def duration_subtract(value,amount):
    return duration_seconds(parse_duration(value)-parse_duration(amount))

def duration_multiply(value,factor):
    if type(factor) is not int or factor<0: raise ValueError('Invalid factor')
    return duration_seconds(parse_duration(value)*factor)

def duration_divide(value,divisor):
    if type(divisor) is not int or divisor<1: raise ValueError('Invalid divisor')
    seconds=parse_duration(value)
    if seconds%divisor: raise ValueError('Nonintegral duration')
    return seconds//divisor

def duration_minimum(*values):
    if not 1<=len(values)<=1000: raise ValueError('Invalid duration selection')
    return min(map(parse_duration,values))

def duration_maximum(*values):
    if not 1<=len(values)<=1000: raise ValueError('Invalid duration selection')
    return max(map(parse_duration,values))

def duration_clamp(value,*,minimum=0,maximum=31536000):
    lo,hi=map(parse_duration,(minimum,maximum))
    if lo>hi: raise ValueError('Reversed duration bounds')
    return min(hi,max(lo,parse_duration(value)))

def duration_ratio(value,interval):
    from fractions import Fraction
    seconds,step=map(parse_duration,(value,interval))
    if not step: raise ValueError('Positive interval required')
    return Fraction(seconds,step)

def duration_slots(value,interval):
    seconds,step=map(parse_duration,(value,interval))
    if not step: raise ValueError('Positive interval required')
    return divmod(seconds,step)

def duration_is_elapsed(start,now,value):
    from datetime import datetime
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError('Aware clock required')
    return now>=duration_deadline(start,value)
