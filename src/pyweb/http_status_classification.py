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
