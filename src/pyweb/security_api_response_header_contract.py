def assert_security_headers(response,*,require_no_store=False,require_hsts=False):
    headers=response.headers
    if headers.get("x-content-type-options","").lower()!="nosniff":raise AssertionError("Missing nosniff")
    if require_no_store and "no-store" not in {item.strip().lower() for item in headers.get("cache-control","").split(",")}:raise AssertionError("Missing no-store")
    if require_hsts:
        directives={}
        for item in headers.get("strict-transport-security","").split(";"):
            key,sep,value=item.strip().partition("=")
            if key.lower() in directives:raise AssertionError("Duplicate HSTS directive")
            directives[key.lower()]=value.strip()
        age=directives.get("max-age","")
        if not age.isascii() or not age.isdigit() or int(age)<31536000:raise AssertionError("Insufficient HSTS max-age")
    return response
