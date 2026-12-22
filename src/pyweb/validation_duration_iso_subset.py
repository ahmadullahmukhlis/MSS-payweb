import re
from decimal import Decimal
_PATTERN=re.compile(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?',re.ASCII)

def duration_parse(value):
    m=_PATTERN.fullmatch(value)
    if not m or not any(m.groups()) or value.endswith('T'): raise ValueError('Invalid day-time duration')
    d,h,n,s=(Decimal(x or '0') for x in m.groups())
    return d*86400+h*3600+n*60+s


def duration_seconds(value):
    return duration_parse(value)


def duration_minutes(value):
    return duration_parse(value)/60


def duration_hours(value):
    return duration_parse(value)/3600


def duration_days(value):
    return duration_parse(value)/86400


def duration_compare(a,b):
    x,y=duration_parse(a),duration_parse(b)
    return (x>y)-(x<y)


def duration_format(seconds):
    s=Decimal(str(seconds))
    if not s.is_finite() or s<0: raise ValueError('Invalid seconds')
    text=format(s,'f')
    if '.' in text: text=text.rstrip('0').rstrip('.')
    return 'PT'+text+'S'


def duration_add(a,b):
    return duration_format(duration_parse(a)+duration_parse(b))


def duration_subtract(a,b):
    return duration_format(duration_parse(a)-duration_parse(b))


def duration_within(value,minimum,maximum):
    return duration_parse(minimum)<=duration_parse(value)<=duration_parse(maximum)
