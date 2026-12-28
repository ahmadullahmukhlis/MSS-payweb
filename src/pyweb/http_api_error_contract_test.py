def assert_error(response,*,status,code=None,forbidden_fields=()):
    if response.status_code!=status:raise AssertionError("Unexpected error status")
    payload=response.json()
    if not isinstance(payload,dict):raise AssertionError("Expected error object")
    if code is not None and payload.get("code")!=code:raise AssertionError("Unexpected error code")
    stack=[payload]
    while stack:
        value=stack.pop()
        if isinstance(value,dict):
            if any(k in value for k in forbidden_fields):raise AssertionError("Forbidden error field exposed")
            stack.extend(value.values())
        elif isinstance(value,list):stack.extend(value)
    return payload

def error_validation_map(response,*,status=422):
    payload=assert_error(response,status=status);errors=payload.get('errors')
    if not (isinstance(errors,dict) and all(isinstance(k,str) and isinstance(v,list) and v and all(isinstance(m,str) for m in v) for k,v in errors.items())): raise AssertionError('Invalid validation errors')
    return errors

def assert_error_fields(response,fields,*,status=422):
    errors=error_validation_map(response,status=status)
    if not (set(errors)==set(fields)): raise AssertionError('Unexpected error fields')
    return errors

def assert_error_message(response,field,message,*,status=422):
    errors=error_validation_map(response,status=status)
    if not (message in errors.get(field,())): raise AssertionError('Missing validation message')
    return errors

def assert_error_media(response,*,problem=False):
    media=response.headers.get('content-type','').split(';')[0].strip().lower()
    if not (media==('application/problem+json' if problem else 'application/json')): raise AssertionError('Unexpected error media')
    return response

def assert_problem_detail(response,*,status,type_uri,title):
    assert_error_media(response,problem=True);p=assert_error(response,status=status)
    if not (p.get('status')==status and p.get('type')==type_uri and p.get('title')==title): raise AssertionError('Unexpected problem details')
    return p

def assert_error_private(response,*,status):
    from .http_api_contract_testing import assert_private_response
    assert_private_response(response)
    return assert_error(response,status=status)

def assert_error_no_text(response,*secrets, status):
    p=assert_error(response,status=status)
    if not (all(isinstance(v,str) and v and v not in response.text for v in secrets)): raise AssertionError('Sensitive text exposed')
    return p

def assert_error_request_id(response,expected,*,status):
    p=assert_error(response,status=status)
    if not (response.headers.get('x-request-id')==expected): raise AssertionError('Unexpected request ID')
    return p

def assert_error_retry_after(response,*,minimum=0,status=429):
    p=assert_error(response,status=status);raw=response.headers.get('retry-after','')
    if not (raw.isascii() and raw.isdigit() and int(raw)>=minimum): raise AssertionError('Invalid retry delay')
    return int(raw)

def assert_error_challenge(response,scheme,*,status=401):
    p=assert_error(response,status=status)
    if not (response.headers.get('www-authenticate','').split(' ',1)[0].lower()==scheme.lower()): raise AssertionError('Unexpected authentication challenge')
    return p

def assert_error_required_keys(response,required,*,status):
    payload=assert_error(response,status=status)
    if not set(required)<=payload.keys():raise AssertionError("Missing error keys")
    return payload

def assert_error_exact_keys(response,keys,*,status):
    payload=assert_error(response,status=status)
    if set(keys)!=payload.keys():raise AssertionError("Unexpected error keys")
    return payload

def assert_error_message_count(response,field,count,*,status=422):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    errors=error_validation_map(response,status=status)
    if len(errors.get(field,()))!=count:raise AssertionError("Unexpected validation message count")
    return errors

def assert_error_no_duplicate_messages(response,*,status=422):
    errors=error_validation_map(response,status=status)
    if any(len(v)!=len(set(v)) for v in errors.values()):raise AssertionError("Duplicate validation messages")
    return errors

def assert_error_status_range(response,*,minimum=400,maximum=599):
    if type(minimum) is not int or type(maximum) is not int or not 400<=minimum<=maximum<=599:raise ValueError("Invalid status bounds")
    if not minimum<=response.status_code<=maximum:raise AssertionError("Unexpected error status")
    return assert_error(response,status=response.status_code)
