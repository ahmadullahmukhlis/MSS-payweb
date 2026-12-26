from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

def _retry_after_uncapped(value, now=None):
    if not isinstance(value,str) or len(value)>128: raise ValueError("Invalid header")
    if any(ord(c)<32 and c!="\t" or ord(c)==127 for c in value): raise ValueError("Invalid header")
    value=value.strip(" \t")
    if value.isascii() and value.isdecimal(): return int(value)
    try: target=parsedate_to_datetime(value)
    except (ValueError,TypeError,OverflowError) as e: raise ValueError("Invalid date") from e
    now=now if now is not None else datetime.now(timezone.utc)
    if target is None or target.utcoffset() is None or not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError("Timezone required")
    import math
    return max(0,math.ceil((target.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds()))


def retry_after(value, now=None, maximum=86400):
    if type(maximum) is not int or maximum<0:
        raise ValueError("Invalid maximum")
    return min(_retry_after_uncapped(value,now),maximum)


def retry_after_header(value):
    from email.utils import format_datetime
    if type(value) is int and 0<=value<=2**31-1:return str(value)
    if isinstance(value,datetime) and value.utcoffset() is not None:return format_datetime(value.astimezone(timezone.utc),usegmt=True)
    raise ValueError("Invalid Retry-After value")

def retry_deadline(value,*,now,maximum=86400):
    from datetime import timedelta
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError('Aware clock required')
    return now.astimezone(timezone.utc)+timedelta(seconds=retry_after(value,now=now,maximum=maximum))

def retry_after_seconds(target,*,now,maximum=86400):
    return retry_after(retry_after_header(target),now=now,maximum=maximum)

def parse_retry_after(values,*,now=None,maximum=86400):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected header inventory')
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError('Ambiguous Retry-After')
    return retry_after(rows[0],now=now,maximum=maximum) if rows else None

def retry_delay(value,*,fallback=1,now=None,maximum=86400):
    if type(fallback) is not int or not 0<=fallback<=maximum: raise ValueError('Invalid fallback')
    try: return retry_after(value,now=now,maximum=maximum)
    except (ValueError,TypeError,OverflowError): return fallback

def retry_after_with_backoff(value,attempt,*,initial=1,maximum=60,now=None):
    if type(attempt) is not int or not 1<=attempt<=100 or type(initial) is not int or type(maximum) is not int or not 0<=initial<=maximum<=86400: raise ValueError('Invalid backoff')
    base=min(maximum,initial*2**(attempt-1))
    return max(base,retry_delay(value,fallback=base,now=now,maximum=maximum))

def retry_fits_budget(value,budget,*,now=None,maximum=86400):
    if type(budget) is not int or budget<0: raise ValueError('Invalid budget')
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid maximum")
    return _retry_after_uncapped(value,now)<=min(budget,maximum)

def retry_after_response(response,value):
    response.headers['Retry-After']=retry_after_header(value)
    return response

def retry_after_report(value,*,now,maximum=86400):
    delay=retry_after(value,now=now,maximum=maximum)
    return {'seconds':delay,'deadline':retry_deadline(value,now=now,maximum=maximum)}

def retry_after_remaining(deadline,*,now):
    import math
    if not isinstance(deadline,datetime) or not isinstance(now,datetime) or deadline.utcoffset() is None or now.utcoffset() is None: raise ValueError('Aware clock required')
    return max(0,math.ceil((deadline.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds()))

def retry_after_batch(values,*,now=None,maximum=86400):
    if not isinstance(values,(list,tuple)) or len(values)>100: raise ValueError('Invalid header batch')
    return tuple(retry_after(v,now=now,maximum=maximum) for v in values)

def retry_after_from_scope(scope,*,now=None,maximum=86400):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return parse_retry_after((v.decode("ascii") for k,v in rows if k.lower()==b"retry-after"),now=now,maximum=maximum)

def retry_after_from_response(response,*,now=None,maximum=86400):
    return parse_retry_after(response.headers.get_list("Retry-After") if hasattr(response.headers,"get_list") else response.headers.getlist("Retry-After"),now=now,maximum=maximum)

def retry_after_type(value):
    if not isinstance(value,str) or len(value)>128: raise ValueError("Invalid header")
    raw=value.strip()
    if raw.isascii() and raw.isdecimal(): return "seconds"
    retry_after(value)
    return "date"

def retry_after_select(values,*,now=None,maximum=86400):
    rows=retry_after_batch(values,now=now,maximum=maximum)
    return max(rows,default=None)

def retry_after_plan(value,*,now,deadline,maximum=86400):
    if not isinstance(deadline,datetime) or deadline.utcoffset() is None: raise ValueError("Aware deadline required")
    if not isinstance(now,datetime) or now.utcoffset() is None or type(maximum) is not int or maximum<0:
        raise ValueError("Invalid retry policy")
    from datetime import timedelta
    delay=_retry_after_uncapped(value,now)
    try:
        candidate=now.astimezone(timezone.utc)+timedelta(seconds=delay)
    except OverflowError:
        return {"retry_at":None,"admitted":False}
    return {"retry_at":candidate,"admitted":delay<=maximum and candidate<=deadline.astimezone(timezone.utc)}

def retry_after_headers(value):
    return {"Retry-After":retry_after_header(value)}

def retry_after_unavailable(value,*,status=503):
    from starlette.responses import Response
    if status not in (429,503): raise ValueError("Unsupported retry status")
    return Response(status_code=status,headers={**retry_after_headers(value),"Cache-Control":"no-store"})

def retry_after_remaining_budget(value,budget,*,now=None,maximum=86400):
    if type(budget) is not int or budget<0: raise ValueError("Invalid budget")
    if type(maximum) is not int or maximum<0:raise ValueError("Invalid maximum")
    delay=_retry_after_uncapped(value,now)
    return None if delay>min(budget,maximum) else budget-delay

def retry_after_schedule(values,*,now,maximum=86400):
    from datetime import timedelta
    if not isinstance(now,datetime) or now.utcoffset() is None: raise ValueError("Aware clock required")
    delays=retry_after_batch(values,now=now,maximum=maximum)
    return tuple(now.astimezone(timezone.utc)+timedelta(seconds=v) for v in delays)

def retry_after_client_decision(response,method,*,now=None,maximum=86400):
    from .http_status_classification import status_retry_method
    if not status_retry_method(response.status_code,method): return {"retry":False,"delay":None}
    delay=retry_after_from_response(response,now=now,maximum=maximum)
    return {"retry":True,"delay":delay}

def retry_budget_policy(*,maximum_attempts=5,maximum_delay=60,total_seconds=300):
    if type(maximum_attempts) is not int or not 1<=maximum_attempts<=100 or type(maximum_delay) is not int or not 0<=maximum_delay<=86400 or type(total_seconds) is not int or not 0<=total_seconds<=8640000:raise ValueError('Invalid retry policy')
    return {'maximum_attempts':maximum_attempts,'maximum_delay':maximum_delay,'total_seconds':total_seconds}

def retry_budget_history(delays,policy):
    p=retry_budget_policy(**policy)
    if not isinstance(delays,(tuple,list)) or len(delays)>p['maximum_attempts'] or any(type(v) is not int or not 0<=v<=p['maximum_delay'] for v in delays) or sum(delays)>p['total_seconds']:raise ValueError('Retry history exceeds budget')
    return tuple(delays)

def retry_budget_remaining(delays,policy):
    p=retry_budget_policy(**policy);rows=retry_budget_history(delays,p)
    return {'attempts':p['maximum_attempts']-len(rows),'seconds':p['total_seconds']-sum(rows)}

def retry_budget_admit(value,delays,policy,*,now,fallback=1):
    p=retry_budget_policy(**policy);remaining=retry_budget_remaining(delays,p)
    if not remaining['attempts']:return None
    if type(fallback) is not int or fallback<0:
        raise ValueError("Invalid fallback")
    try:
        delay=_retry_after_uncapped(value,now)
    except (ValueError,TypeError,OverflowError):
        delay=min(fallback,p["maximum_delay"])
    return delay if delay<=min(remaining["seconds"],p["maximum_delay"]) else None

def retry_budget_append(value,delays,policy,*,now,fallback=1):
    rows=retry_budget_history(delays,policy);delay=retry_budget_admit(value,rows,policy,now=now,fallback=fallback)
    if delay is None:raise RuntimeError('Retry budget exhausted')
    return (*rows,delay)

def retry_budget_deadline(value,delays,policy,*,now,deadline):
    from datetime import timedelta
    if now.utcoffset() is None or deadline.utcoffset() is None:raise ValueError('Aware clock required')
    delay=retry_budget_admit(value,delays,policy,now=now)
    if delay is None:return None
    target=now.astimezone(timezone.utc)+timedelta(seconds=delay)
    return target.astimezone(now.tzinfo) if target<=deadline.astimezone(timezone.utc) else None

def retry_budget_response(response,method,delays,policy,*,now):
    from .http_status_classification import status_retry_method
    if not status_retry_method(response.status_code,method):return None
    p=retry_budget_policy(**policy)
    headers=response.headers
    rows=headers.get_list("Retry-After") if hasattr(headers,"get_list") else headers.getlist("Retry-After")
    if len(rows)>1:
        raise ValueError("Ambiguous Retry-After")
    if rows:
        _retry_after_uncapped(rows[0],now)
    return retry_budget_admit(rows[0] if rows else None,delays,p,now=now)

def retry_budget_report(delays,policy):
    rows=retry_budget_history(delays,policy);remaining=retry_budget_remaining(rows,policy)
    return {'used_attempts':len(rows),'used_seconds':sum(rows),'remaining':remaining,'exhausted':remaining['attempts']==0}

def retry_budget_checkpoint(delays,policy):
    return {'policy':retry_budget_policy(**policy),'delays':retry_budget_history(delays,policy)}

def retry_budget_restore(document):
    if not isinstance(document,dict) or set(document)!={'policy','delays'}:raise ValueError('Invalid checkpoint')
    return retry_budget_checkpoint(document['delays'],document['policy'])
