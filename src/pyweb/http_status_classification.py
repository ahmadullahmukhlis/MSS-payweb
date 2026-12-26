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

def status_code_counts(statuses):
    from collections import Counter
    groups=status_groups(statuses)
    return dict(Counter(v for values in groups.values() for v in values))

def status_slo_policy(*,minimum_success=0.99,maximum_server_error=0.01,minimum_samples=1):
    if any(type(v) not in (int,float) or not 0<=v<=1 for v in (minimum_success,maximum_server_error)) or type(minimum_samples) is not int or minimum_samples<1:raise ValueError('Invalid SLO')
    return {'minimum_success':minimum_success,'maximum_server_error':maximum_server_error,'minimum_samples':minimum_samples}

def status_slo_report(statuses,policy):
    p=status_slo_policy(**policy);groups=status_histogram(statuses);n=sum(groups.values());success=groups.get('success',0);errors=groups.get('server_error',0)
    issues=tuple(k for k,v in [('samples',n<p['minimum_samples']),('success',n and success/n<p['minimum_success']),('server_error',n and errors/n>p['maximum_server_error'])] if v)
    return {'count':n,'success':success,'server_errors':errors,'issues':issues,'ready':not issues}

def status_slo_require(statuses,policy):
    r=status_slo_report(statuses,policy)
    if not r['ready']:raise RuntimeError('HTTP service SLO failed')
    return r

def status_slo_fleet(inventory,policies):
    if not isinstance(inventory,dict) or not isinstance(policies,dict) or inventory.keys()!=policies.keys() or len(inventory)>100:raise ValueError('Invalid service inventory')
    return {k:status_slo_report(v,policies[k]) for k,v in inventory.items()}

def status_slo_failed_services(inventory,policies):
    return tuple(k for k,v in status_slo_fleet(inventory,policies).items() if not v['ready'])

def status_retry_indices(statuses,method):
    from itertools import islice
    rows=tuple(islice(statuses,1001))
    if len(rows)>1000:raise ValueError('Status budget exceeded')
    return tuple(i for i,v in enumerate(rows) if status_retry_method(v,method))

def status_require_class(status,expected):
    if status_class(status)!=expected:raise ValueError('Unexpected status class')
    return status

def status_contract_batch(responses,*,method='GET'):
    from itertools import islice
    rows=tuple(islice(responses,1001))
    if len(rows)>1000:raise ValueError('Response budget exceeded')
    return tuple(status_response_report(v,method=method) for v in rows)

def status_histogram_delta(before,after):
    a,b=map(status_code_counts,(before,after))
    return {k:b.get(k,0)-a.get(k,0) for k in sorted(a.keys()|b.keys()) if a.get(k,0)!=b.get(k,0)}


def status_failure_streaks(statuses, *, server_only=False, minimum=1, maximum=10000):
    """Report contiguous failure runs with zero-based inclusive start/exclusive end."""
    from itertools import islice
    if type(server_only) is not bool or type(minimum) is not int or minimum<1:
        raise ValueError("Invalid failure policy")
    if type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid status budget")
    runs=[]
    start=None
    count=0
    longest=0
    errors=0
    for index,status in enumerate(islice(statuses,maximum+1)):
        if index>=maximum:raise ValueError("Status budget exceeded")
        kind=status_class(status)
        count=index+1
        failed=kind=="server_error" or (not server_only and kind=="client_error")
        if failed:
            errors+=1
            if start is None:start=index
        elif start is not None:
            length=index-start
            longest=max(longest,length)
            if length>=minimum:runs.append({"start":start,"end":index,"length":length})
            start=None
    if start is not None:
        length=count-start
        longest=max(longest,length)
        if length>=minimum:runs.append({"start":start,"end":count,"length":length})
    return {"runs":runs,"longest":longest,"samples":count,"errors":errors,
            "error_rate":errors/count if count else None}
