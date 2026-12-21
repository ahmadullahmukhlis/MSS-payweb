from http import HTTPStatus

def status_class(status):
    if isinstance(status,bool) or not isinstance(status,int) or not 100<=status<=599:
        raise ValueError("Invalid HTTP status")
    return ("informational","success","redirection","client_error","server_error")[status//100-1]

def status_phrase(status):
    status_class(status)
    try: return HTTPStatus(status).phrase
    except ValueError: return None


def is_retryable_status(status,*,include_conflict=False):
    status_class(status)
    if type(include_conflict) is not bool:raise ValueError("Invalid retry policy")
    return status in (408,425,429,500,502,503,504) or (include_conflict and status==409)

def is_success(status):
    return status_class(status)=='success'

def is_redirect(status):
    return status_class(status)=='redirection'

def is_client_error(status):
    return status_class(status)=='client_error'

def is_server_error(status):
    return status_class(status)=='server_error'

def allows_body(status,*,method='GET'):
    status_class(status)
    if not isinstance(method,str) or not method: raise ValueError('Invalid method')
    return method.upper()!='HEAD' and not (100<=status<200 or status in (204,205,304) or method.upper()=='CONNECT' and 200<=status<300)

def requires_location(status):
    status_class(status)
    return status in (301,302,303,307,308)

def status_report(status):
    return {'status':status,'class':status_class(status),'phrase':status_phrase(status),'retryable':is_retryable_status(status),'allows_body':allows_body(status)}

def require_success(status):
    if not is_success(status): raise ValueError('Expected successful response')
    return status

def status_histogram(statuses):
    from collections import Counter
    from itertools import islice
    rows=tuple(islice(statuses,10001))
    if len(rows)>10000: raise ValueError('Status budget exceeded')
    return dict(Counter(status_class(v) for v in rows))

def retryable_statuses(statuses,*,include_conflict=False):
    from itertools import islice
    rows=tuple(islice(statuses,1001))
    if len(rows)>1000: raise ValueError('Status budget exceeded')
    return tuple(dict.fromkeys(v for v in rows if is_retryable_status(v,include_conflict=include_conflict)))

def require_status(status,allowed):
    from itertools import islice
    if isinstance(allowed,(str,bytes)): raise ValueError("Expected status inventory")
    rows=tuple(islice(allowed,501))
    if not rows or len(rows)>500: raise ValueError("Invalid status inventory")
    status_class(status)
    for value in rows: status_class(value)
    if status not in rows: raise ValueError("Unexpected response status")
    return status

def status_groups(statuses):
    from itertools import islice
    rows=tuple(islice(statuses,10001))
    if len(rows)>10000: raise ValueError("Status budget exceeded")
    result={}
    for value in rows: result.setdefault(status_class(value),[]).append(value)
    return {k:tuple(v) for k,v in result.items()}

def status_error_rate(statuses,*,server_only=False):
    if type(server_only) is not bool: raise ValueError("Invalid error policy")
    counts=status_histogram(statuses)
    count=sum(counts.values())
    errors=counts.get("server_error",0)+(0 if server_only else counts.get("client_error",0))
    return errors/count if count else None

def status_success_rate(statuses):
    counts=status_histogram(statuses)
    total=sum(counts.values())
    return counts.get("success",0)/total if total else None

def status_retry_method(status,method,*,allow_non_idempotent=False):
    from .http_methods import is_idempotent
    if type(allow_non_idempotent) is not bool: raise ValueError("Invalid retry policy")
    idempotent=is_idempotent(method)
    return is_retryable_status(status) and (idempotent or allow_non_idempotent)

def status_body_contract(status,body,*,method="GET"):
    if not isinstance(body,bytes): raise TypeError("Expected bytes")
    if body and not allows_body(status,method=method): raise ValueError("Forbidden response body")
    return body

def status_requires_authenticate(status):
    status_class(status)
    return status==401

def status_header_contract(status,headers):
    from collections.abc import Mapping
    if not isinstance(headers,Mapping) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in headers.items()): raise ValueError("Invalid headers")
    status_class(status)
    values={k.lower():v for k,v in headers.items()}
    required={401:"www-authenticate",405:"allow",407:"proxy-authenticate"}.get(status)
    if required and not values.get(required,"").strip(): raise ValueError("Missing required response header")
    return True

def status_response_report(response,*,method="GET"):
    status=response.status_code
    return {**status_report(status),"allows_body":allows_body(status,method=method),"headers_valid":status_header_contract(status,response.headers)}

def status_retry_plan(status,method,retry_after_value=None,*,now=None,maximum=60):
    from .http_retry_after import retry_delay
    if type(maximum) is not int or not 1<=maximum<=86400: raise ValueError("Invalid retry budget")
    if not status_retry_method(status,method): return None
    return retry_delay(retry_after_value,fallback=1,now=now,maximum=maximum)
