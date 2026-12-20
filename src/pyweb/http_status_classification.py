from http import HTTPStatus

def status_class(status):
    if isinstance(status,bool) or not isinstance(status,int) or not 100<=status<=599:
        raise ValueError("Invalid HTTP status")
    return ("informational","success","redirection","client_error","server_error")[status//100-1]

def status_phrase(status):
    status_class(status)
    try: return HTTPStatus(status).phrase
    except ValueError: return None
