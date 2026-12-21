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
