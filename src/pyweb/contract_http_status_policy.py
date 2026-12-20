def status_class(code):
    if type(code) is not int or not 100<=code<=599:
        raise ValueError("Invalid HTTP status")
    return code//100

def is_informational(code):
    return status_class(code)==1

def is_redirect(code):
    return status_class(code)==3

def is_client_error(code):
    return status_class(code)==4

def is_server_error(code):
    return status_class(code)==5
