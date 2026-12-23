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

def duration_exact(value,*,maximum_seconds=3155760000):
    from decimal import localcontext
    if type(maximum_seconds) is not int or not 0<=maximum_seconds<=3155760000 or not isinstance(value,str) or len(value)>128:raise ValueError('Invalid duration budget')
    with localcontext() as ctx:
        ctx.prec=160;result=duration_parse(value)
    if result>maximum_seconds:raise ValueError('Duration exceeds budget')
    return result

def duration_microseconds(value):
    from fractions import Fraction
    micros=Fraction(duration_exact(value))*1000000
    if micros.denominator!=1:raise ValueError('Sub-microsecond precision')
    return micros.numerator

def duration_timedelta(value):
    from datetime import timedelta
    return timedelta(microseconds=duration_microseconds(value))

def duration_from_timedelta(value):
    from datetime import timedelta
    if not isinstance(value,timedelta) or value<timedelta(0):raise ValueError('Nonnegative timedelta required')
    micros=value//timedelta(microseconds=1)
    return duration_from_microseconds(micros)

def duration_from_microseconds(value):
    if type(value) is not int or not 0<=value<=3155760000000000:raise ValueError('Invalid microseconds')
    whole,frac=divmod(value,1000000)
    return 'PT'+str(whole)+('.'+str(frac).zfill(6).rstrip('0') if frac else '')+'S'

def duration_canonical_components(value):
    micros=duration_microseconds(value);seconds,fraction=divmod(micros,1000000);days,seconds=divmod(seconds,86400);hours,seconds=divmod(seconds,3600);minutes,seconds=divmod(seconds,60)
    return {'days':days,'hours':hours,'minutes':minutes,'seconds':seconds,'microseconds':fraction}

def duration_canonical(value):
    row=duration_canonical_components(value);d,h,m,s,f=(row[k] for k in ('days','hours','minutes','seconds','microseconds'));date=str(d)+'D' if d else '';clock=(str(h)+'H' if h else '')+(str(m)+'M' if m else '')+((str(s)+('.'+str(f).zfill(6).rstrip('0') if f else '')+'S') if s or f else '')
    return 'P'+date+('T'+clock if clock else '') if date or clock else 'PT0S'

def duration_scale(value,factor):
    from fractions import Fraction
    if type(factor) not in (int,str,Decimal) or len(str(factor))>64:raise ValueError('Exact factor required')
    d=Decimal(str(factor))
    if not d.is_finite() or d<0 or abs(d.as_tuple().exponent)>64:raise ValueError('Invalid factor')
    micros=Fraction(duration_microseconds(value))*Fraction(d)
    if micros.denominator!=1:raise ValueError('Sub-microsecond precision')
    return duration_from_microseconds(micros.numerator)

def duration_divmod(value,step):
    a,b=duration_microseconds(value),duration_microseconds(step)
    if not b:raise ValueError('Positive divisor required')
    q,r=divmod(a,b)
    return q,duration_from_microseconds(r)

def duration_deadline(start,value):
    from datetime import datetime
    if not isinstance(start,datetime) or start.utcoffset() is None:raise ValueError('Timezone-aware start required')
    from datetime import timezone
    return start.astimezone(timezone.utc)+duration_timedelta(value)
