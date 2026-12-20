def assert_private_page(response):
    directives={x.strip().lower() for x in response.headers.get("cache-control","").split(",")}
    if "no-store" not in directives:raise AssertionError("Inertia response must not be stored")
    if response.headers.get("x-content-type-options","").lower()!="nosniff":raise AssertionError("Missing nosniff")
    vary={x.strip().lower() for x in response.headers.get("vary","").split(",")}
    if "x-inertia" not in vary and "*" not in vary:raise AssertionError("Missing Inertia Vary")
    return response

def header_tokens(response,name):
    return frozenset(token.strip().lower() for value in response.headers.getlist(name) for token in value.split(",") if token.strip())

def has_no_store(response):
    return "no-store" in header_tokens(response,"cache-control")

def has_nosniff(response):
    return tuple(v.lower() for v in response.headers.getlist("x-content-type-options"))==("nosniff",)

def has_inertia_vary(response):
    return bool(header_tokens(response,"vary")&{"x-inertia","*"})

def has_cache_validators(response):
    return any(k in response.headers for k in ("etag","last-modified","expires"))

def security_report(response):
    return {"no_store":has_no_store(response),"nosniff":has_nosniff(response),"vary":has_inertia_vary(response),"cache_validators":has_cache_validators(response)}

def security_violations(response,*,reject_validators=True):
    r=security_report(response)
    return tuple(k for k in ("no_store","nosniff","vary") if not r[k])+ (("cache_validators",) if reject_validators and r["cache_validators"] else ())

def assert_strict_private_page(response,*,reject_validators=True):
    if security_violations(response,reject_validators=reject_validators):
        raise AssertionError("Inertia security policy failed")
    return response

def assert_private_pages(responses):
    from itertools import islice
    rows=tuple(islice(responses,101))
    if not 1<=len(rows)<=100:
        raise ValueError("Invalid response selection")
    return tuple(assert_strict_private_page(r) for r in rows)

def assert_private_json(response):
    assert_strict_private_page(response)
    if response.headers.get("content-type","").split(";")[0].strip().lower()!="application/json" or response.headers.get("x-inertia")!="true":
        raise AssertionError("Expected Inertia JSON response")
    return response
