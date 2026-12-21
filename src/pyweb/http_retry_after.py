from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

def retry_after(value, now=None, maximum=86400):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid maximum")
    if not isinstance(value,str) or len(value)>128: raise ValueError("Invalid header")
    value=value.strip()
    if value.isascii() and value.isdecimal(): return min(int(value),maximum)
    try: target=parsedate_to_datetime(value)
    except (ValueError,TypeError,OverflowError) as e: raise ValueError("Invalid date") from e
    now=now if now is not None else datetime.now(timezone.utc)
    if target.tzinfo is None or now.utcoffset() is None: raise ValueError("Timezone required")
    import math
    return min(maximum,max(0,math.ceil((target.astimezone(timezone.utc)-now.astimezone(timezone.utc)).total_seconds())))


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
    return retry_after(value,now=now,maximum=maximum)<=budget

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
