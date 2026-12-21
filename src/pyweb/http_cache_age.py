from datetime import datetime,timezone
def cache_age(date: datetime, now: datetime, age: int=0):
    if date.utcoffset() is None or now.utcoffset() is None:
        raise ValueError("Timezone required")
    if type(age) is not int or age<0:
        raise ValueError("Invalid age")
    return max(age,0,int((now.astimezone(timezone.utc)-date.astimezone(timezone.utc)).total_seconds()))

def parse_age(value):
    if not isinstance(value,str) or not value.isascii() or not value.isdecimal() or len(value)>20: raise ValueError('Invalid Age header')
    return min(int(value),2147483648)

def age_header(seconds):
    if type(seconds) is not int or seconds<0: raise ValueError('Invalid age')
    return str(min(seconds,2147483648))

def parse_http_date(value):
    from email.utils import parsedate_to_datetime
    if not isinstance(value,str) or len(value)>128: raise ValueError('Invalid date')
    try: result=parsedate_to_datetime(value)
    except (ValueError,TypeError,OverflowError): raise ValueError('Invalid date') from None
    if result.utcoffset() is None: raise ValueError('Expected aware HTTP date')
    return result.astimezone(timezone.utc)

def corrected_initial_age(date,request_time,response_time,age=0):
    if any(v.utcoffset() is None for v in (date,request_time,response_time)) or type(age) is not int or age<0: raise ValueError('Invalid age metadata')
    request_time,response_time=request_time.astimezone(timezone.utc),response_time.astimezone(timezone.utc)
    if response_time<request_time: raise ValueError('Reversed response time')
    apparent=max(0,(response_time-date.astimezone(timezone.utc)).total_seconds())
    return max(apparent,age+(response_time-request_time).total_seconds())

def current_age(date,request_time,response_time,now,age=0):
    if now.utcoffset() is None or now.astimezone(timezone.utc)<response_time.astimezone(timezone.utc): raise ValueError('Invalid observation time')
    return corrected_initial_age(date,request_time,response_time,age)+(now.astimezone(timezone.utc)-response_time.astimezone(timezone.utc)).total_seconds()

def freshness_remaining(max_age,age):
    from math import isfinite
    if type(max_age) is not int or max_age<0 or type(age) not in (int,float) or not isfinite(age) or age<0: raise ValueError('Invalid freshness metadata')
    return max(0,max_age-age)

def is_fresh(max_age,age):
    return freshness_remaining(max_age,age)>0

def staleness(max_age,age):
    freshness_remaining(max_age,age)
    return max(0,age-max_age)

def age_from_headers(date_value,age_value,*,now):
    return cache_age(parse_http_date(date_value),now,parse_age(age_value))

def age_report(max_age,age):
    return {'age':age,'fresh':is_fresh(max_age,age),'remaining':freshness_remaining(max_age,age),'staleness':staleness(max_age,age)}
