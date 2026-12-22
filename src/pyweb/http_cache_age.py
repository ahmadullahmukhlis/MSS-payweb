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


def freshness_deadline(date,max_age):
    from datetime import timedelta
    freshness_remaining(max_age,0)
    if date.utcoffset() is None:raise ValueError('Aware date required')
    return date.astimezone(timezone.utc)+timedelta(seconds=max_age)


def age_header_value(date,now,age=0):
    return age_header(cache_age(date,now,age))


def age_response(response,date,now,age=0):
    response.headers['Age']=age_header_value(date,now,age)
    return response


def age_from_response(response,*,now):
    dates=response.headers.getlist('date');ages=response.headers.getlist('age')
    if len(dates)!=1 or len(ages)>1:raise ValueError('Ambiguous cache metadata')
    return cache_age(parse_http_date(dates[0]),now,parse_age(ages[0]) if ages else 0)


def freshness_state(max_age,age,*,stale_while_revalidate=0):
    remaining=freshness_remaining(max_age,age);freshness_remaining(stale_while_revalidate,0)
    return 'fresh' if remaining>0 else 'stale' if age<max_age+stale_while_revalidate else 'expired'


def cache_age_decision(max_age,age,*,stale_while_revalidate=0):
    state=freshness_state(max_age,age,stale_while_revalidate=stale_while_revalidate)
    return {**age_report(max_age,age),'state':state,'serve':state!='expired','revalidate':state!='fresh'}


def cache_age_inventory(entries,*,now):
    if not isinstance(entries,dict) or len(entries)>1000:raise ValueError('Invalid entries')
    return {k:cache_age(v['date'],now,v.get('age',0)) for k,v in entries.items()}


def cache_age_expired(entries,*,now):
    ages=cache_age_inventory(entries,now=now)
    return tuple(k for k,v in ages.items() if not is_fresh(entries[k]['max_age'],v))


def cache_age_report(entries,*,now):
    ages=cache_age_inventory(entries,now=now)
    return {k:cache_age_decision(entries[k]['max_age'],v,stale_while_revalidate=entries[k].get('stale_while_revalidate',0)) for k,v in ages.items()}


def cache_age_revalidate(response,*,now,max_age,stale_while_revalidate=0):
    return cache_age_decision(max_age,age_from_response(response,now=now),stale_while_revalidate=stale_while_revalidate)

def corrected_age_entry(entry):
    if not isinstance(entry,dict) or not {'date','request_time','response_time','age','max_age'}<=entry.keys() or not entry.keys()<={'date','request_time','response_time','age','max_age','stale_while_revalidate'}:raise ValueError('Invalid entry')
    corrected_initial_age(entry['date'],entry['request_time'],entry['response_time'],entry['age']);freshness_remaining(entry['max_age'],0);freshness_remaining(entry.get('stale_while_revalidate',0),0)
    return dict(entry)

def corrected_age_at(entry,now):
    r=corrected_age_entry(entry)
    return current_age(r['date'],r['request_time'],r['response_time'],now,r['age'])

def corrected_age_decision(entry,now):
    r=corrected_age_entry(entry)
    return cache_age_decision(r['max_age'],corrected_age_at(r,now),stale_while_revalidate=r.get('stale_while_revalidate',0))

def corrected_age_deadline(entry):
    from datetime import timedelta
    r=corrected_age_entry(entry);initial=corrected_initial_age(r['date'],r['request_time'],r['response_time'],r['age'])
    return r['response_time'].astimezone(timezone.utc)+timedelta(seconds=max(0,r['max_age']-initial))

def corrected_age_inventory(entries,now):
    if not isinstance(entries,dict) or len(entries)>1000:raise ValueError('Invalid entries')
    return {k:corrected_age_decision(v,now) for k,v in entries.items()}

def corrected_age_revalidate_keys(entries,now):
    return tuple(k for k,v in corrected_age_inventory(entries,now).items() if v['revalidate'])

def corrected_age_require_fresh(entry,now):
    r=corrected_age_decision(entry,now)
    if not r['fresh']:raise LookupError('Response stale')
    return r

def corrected_age_header(entry,now):
    return age_header(int(corrected_age_at(entry,now)))

def corrected_age_apply(response,entry,now):
    response.headers['Age']=corrected_age_header(entry,now)
    return response

def corrected_age_summary(entries,now):
    from collections import Counter
    rows=corrected_age_inventory(entries,now)
    return {'count':len(rows),'states':dict(Counter(v['state'] for v in rows.values()))}
