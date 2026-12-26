from datetime import datetime,timezone


def _header_lines(response, name):
    headers = response.headers
    if hasattr(headers, "get_list"):
        return headers.get_list(name)
    if hasattr(headers, "getlist"):
        return headers.getlist(name)
    raise TypeError("Expected multi-value response headers")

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
    dates=_header_lines(response, 'date');ages=_header_lines(response, 'age')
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

def transport_age_metadata(*,date,request_time,response_time,age=0):
    corrected_initial_age(date,request_time,response_time,age)
    return {"date":date,"request_time":request_time,"response_time":response_time,"age":age}

def transport_age_from_response(response,*,request_time,response_time):
    dates=_header_lines(response, "date");ages=_header_lines(response, "age")
    if len(dates)!=1 or len(ages)>1:raise ValueError("Ambiguous cache metadata")
    return transport_age_metadata(date=parse_http_date(dates[0]),request_time=request_time,response_time=response_time,age=parse_age(ages[0]) if ages else 0)

def transport_current_age(metadata,now):
    return current_age(**metadata,now=now)

def transport_age_header(metadata,now):
    from math import ceil
    return age_header(ceil(transport_current_age(metadata,now)))

def transport_cache_directives(response):
    from .http_cache_policy import parse_directives
    lines=_header_lines(response, "cache-control")
    return parse_directives(",".join(lines)) if lines else {}

def transport_freshness_lifetime(response, *, shared=False, date=None):
    """Use explicit cache directives before Expires; never guess freshness."""
    from .http_cache_policy import age_seconds
    if type(shared) is not bool:
        raise ValueError("Invalid cache mode")
    directives = transport_cache_directives(response)
    value = directives.get("s-maxage", directives.get("max-age")) if shared else directives.get("max-age")
    if value is not None:
        return age_seconds(value)
    expires = _header_lines(response, "expires")
    if len(expires) != 1:
        return 0
    try:
        if date is None:
            dates = _header_lines(response, "date")
            if len(dates) != 1:
                return 0
            date = parse_http_date(dates[0])
        if not isinstance(date, datetime) or date.utcoffset() is None:
            return 0
        target = parse_http_date(expires[0])
    except (ValueError, TypeError, OverflowError):
        return 0
    return max(0, int((target - date.astimezone(timezone.utc)).total_seconds()))


def transport_cache_decision(response,metadata,now,*,shared=False):
    from .http_cache_policy import age_seconds
    d=transport_cache_directives(response);age=transport_current_age(metadata,now);lifetime=transport_freshness_lifetime(response,shared=shared,date=metadata.get("date"))
    if "no-store" in d or any(v.strip()=="*" for line in _header_lines(response, "vary") for v in line.split(",")) or shared and ("private" in d or _header_lines(response, "set-cookie")):state="forbidden"
    elif "no-cache" in d:state="revalidate"
    elif age<lifetime:state="fresh"
    elif "must-revalidate" in d or shared and ("proxy-revalidate" in d or "s-maxage" in d):state="revalidate"
    elif age<lifetime+age_seconds(d.get("stale-while-revalidate","0")):state="stale"
    else:state="revalidate"
    return {"state":state,"age":age,"lifetime":lifetime,"serve":state in ("fresh","stale")}

def transport_cache_apply(response,metadata,now,*,shared=False):
    report=transport_cache_decision(response,metadata,now,shared=shared)
    if not report["serve"]:raise ValueError("Cached response not reusable")
    response.headers["Age"]=transport_age_header(metadata,now)
    return response

def transport_cache_require_fresh(response,metadata,now,*,shared=False):
    result=transport_cache_decision(response,metadata,now,shared=shared)
    if result["state"]!="fresh":raise ValueError("Fresh response required")
    return result

def transport_cache_stale_if_error(response,metadata,now,*,shared=False):
    from .http_cache_policy import age_seconds
    d=transport_cache_directives(response);result=transport_cache_decision(response,metadata,now,shared=shared)
    if result["state"]=="forbidden" or any(k in d for k in ("no-cache","must-revalidate")) or shared and any(k in d for k in ("proxy-revalidate","s-maxage")):return False
    limit=age_seconds(d.get("stale-if-error","0"))
    return 0<=result["age"]-result["lifetime"]<limit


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


def transport_request_decision(response,metadata,now,*,method="GET",request_control=None,
                               shared=False,authenticated=False,origin_error=False):
    """Conservative request-aware reuse of an already selected cache variant.

    The caller must match the URI and Vary keys and isolate private entries
    by principal. This function does not store responses or validate credentials.
    """
    from .http_cache_policy import parse_directives,age_seconds
    if any(type(v) is not bool for v in (shared,authenticated,origin_error)):
        raise ValueError("Invalid cache mode")
    if not isinstance(method,str) or not method or len(method)>32:
        raise ValueError("Invalid request method")
    if request_control is not None and (not isinstance(request_control,str) or len(request_control)>8192):
        raise ValueError("Invalid request cache directives")
    request=parse_directives(request_control) if request_control else {}
    fallback="gateway-timeout" if "only-if-cached" in request else "origin"
    directives=transport_cache_directives(response)
    report=transport_cache_decision(response,metadata,now,shared=shared)
    age,lifetime=report["age"],report["lifetime"]
    def decision(state):
        return {**report,"state":state,"serve":state in (
            "fresh","max-stale","stale-if-error","stale-while-revalidate")}
    if (method not in ("GET","HEAD") or response.status_code!=200
            or report["state"]=="forbidden" or "no-store" in request
            or "no-cache" in request or "no-cache" in directives
            or shared and authenticated and "public" not in directives):
        return decision(fallback)
    if "max-age" in request and age>age_seconds(request["max-age"]):
        return decision(fallback)
    if "min-fresh" in request and lifetime-age<age_seconds(request["min-fresh"]):
        return decision(fallback)
    if age<lifetime:return decision("fresh")
    if ("must-revalidate" in directives or shared and
            any(k in directives for k in ("s-maxage","proxy-revalidate"))):
        return decision(fallback)
    stale=age-lifetime
    if "max-stale" in request:
        allowed=request["max-stale"]
        return decision("max-stale" if allowed is True or stale<=age_seconds(allowed) else fallback)
    if origin_error and transport_cache_stale_if_error(response,metadata,now,shared=shared):
        return decision("stale-if-error")
    if report["state"]=="stale" and "only-if-cached" not in request:
        return decision("stale-while-revalidate")
    return decision(fallback)


def transport_request_apply(response,metadata,now,**options):
    """Set Age only when the request's cache reuse policy permits serving."""
    report=transport_request_decision(response,metadata,now,**options)
    if not report["serve"]:raise ValueError("Cached response not reusable for request")
    response.headers["Age"]=transport_age_header(metadata,now)
    return response


def corrected_age_refresh_plan(entries,now,*,lead_seconds=0,limit=100):
    """Plan cache refreshes by freshness deadline, without reading response bodies."""
    from math import isfinite
    if not isinstance(now,datetime) or now.utcoffset() is None:
        raise ValueError("Expected aware clock")
    if type(lead_seconds) not in (int,float) or not isfinite(lead_seconds) or not 0<=lead_seconds<=86400 or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("Invalid refresh policy")
    if not isinstance(entries,dict) or len(entries)>1000 or any(not isinstance(key,str) or not key for key in entries):
        raise ValueError("Invalid entries")
    instant=now.astimezone(timezone.utc)
    rows=[]
    for key,entry in entries.items():
        decision=corrected_age_decision(entry,instant)
        deadline=corrected_age_deadline(entry)
        if decision["revalidate"] or (deadline-instant).total_seconds()<=lead_seconds:
            rows.append({"key":key,"deadline":deadline,"state":decision["state"]})
    rows.sort(key=lambda row:row["deadline"])
    return {"selected":tuple(rows[:limit]),"due":len(rows),"deferred":max(0,len(rows)-limit)}
