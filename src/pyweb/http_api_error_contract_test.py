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
