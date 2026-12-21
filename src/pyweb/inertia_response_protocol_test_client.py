def assert_page(response,*,component,status=200,required_props=()):
    if response.status_code!=status:raise AssertionError("Unexpected page status")
    if response.headers.get("X-Inertia")!="true":raise AssertionError("Missing Inertia response header")
    if "x-inertia" not in {v.strip().lower() for v in response.headers.get("Vary","").split(",")}:raise AssertionError("Missing Vary")
    if "no-store" not in {v.strip().lower() for v in response.headers.get("Cache-Control","").split(",")}:raise AssertionError("Missing no-store")
    page=response.json()
    if not isinstance(page,dict) or page.get("component")!=component or not isinstance(page.get("props"),dict):raise AssertionError("Invalid page envelope")
    if not set(required_props)<=page["props"].keys():raise AssertionError("Missing required props")
    return page

def validate_page_envelope(page):
    import re
    from .inertia import local_url,key
    if not isinstance(page,dict) or not isinstance(page.get("component"),str) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",page["component"]) or not isinstance(page.get("props"),dict) or any(not key(k) for k in page["props"]) or not isinstance(page.get("version"),str) or any(type(page.get(k)) is not bool for k in ("clearHistory","encryptHistory")):raise AssertionError("Invalid page envelope")
    try:local_url(page.get("url"))
    except ValueError:raise AssertionError("Invalid page URL") from None
    return page

def strict_page(response,*,component,version=None,status=200,required_props=(),max_bytes=1048576):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid response budget")
    if len(response.content)>max_bytes:raise AssertionError("Page exceeds budget")
    if response.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise AssertionError("Expected JSON")
    page=validate_page_envelope(assert_page(response,component=component,status=status,required_props=required_props))
    if version is not None and page["version"]!=version:raise AssertionError("Version mismatch")
    return page

def request_headers(*,version=None):
    result={"X-Inertia":"true","Accept":"application/json"}
    if version is not None:
        if not isinstance(version,str) or not version or len(version)>256 or not version.isascii() or any(ord(c)<33 or ord(c)==127 for c in version):raise ValueError("Invalid version")
        result["X-Inertia-Version"]=version
    return result

def partial_headers(component,props,*,version=None):
    import re
    from .inertia import key
    if not isinstance(component,str) or len(component)>200 or not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",component) or not isinstance(props,(list,tuple)) or not 1<=len(props)<=100 or any(not key(p) for p in props) or len(set(props))!=len(props):raise ValueError("Invalid partial request")
    return {**request_headers(version=version),"X-Inertia-Partial-Component":component,"X-Inertia-Partial-Data":",".join(props)}

def assert_exact_props(page,props):
    page=validate_page_envelope(page)
    if not isinstance(props,(tuple,list)) or set(page["props"])!=set(props):raise AssertionError("Unexpected props")
    return page

def assert_history(page,*,encrypted,cleared):
    if type(encrypted) is not bool or type(cleared) is not bool:raise ValueError("Invalid expectations")
    page=validate_page_envelope(page)
    if page["encryptHistory"] is not encrypted or page["clearHistory"] is not cleared:raise AssertionError("History flags mismatch")
    return page

def assert_location(response,expected):
    from .inertia import local_url
    if response.status_code!=409 or response.headers.get("x-inertia-location")!=local_url(expected) or "no-store" not in {v.strip().lower() for v in response.headers.get("cache-control","").split(",")}:raise AssertionError("Invalid Inertia location")
    return expected

def assert_redirect(response,target,*,mutation=False):
    from .inertia import local_url
    if type(mutation) is not bool:raise ValueError("Invalid redirect policy")
    if response.status_code!=(303 if mutation else 302) or response.headers.get("location")!=local_url(target):raise AssertionError("Unexpected redirect")
    return target

def get_page(client,path,*,component,version=None,props=None):
    from .inertia import local_url
    headers=request_headers(version=version) if props is None else partial_headers(component,props,version=version)
    return strict_page(client.get(local_url(path),headers=headers,follow_redirects=False),component=component,version=version,required_props=props or ())

def page_report(page):
    page=validate_page_envelope(page)
    return {"component":page["component"],"version":page["version"],"prop_names":tuple(sorted(page["props"])),"clear_history":page["clearHistory"],"encrypt_history":page["encryptHistory"]}

def assert_prop_value(page,name,expected):
    page=validate_page_envelope(page)
    if name not in page["props"] or page["props"][name]!=expected:raise AssertionError("Unexpected prop value")
    return page

def assert_absent_props(page,names):
    page=validate_page_envelope(page)
    if set(names)&page["props"].keys():raise AssertionError("Unexpected exposed prop")
    return page

def assert_page_url(page,expected):
    from .inertia import local_url
    page=validate_page_envelope(page)
    if page["url"]!=local_url(expected):raise AssertionError("Unexpected page URL")
    return page

def assert_partial_reload(client,path,*,component,props,version=None):
    page=get_page(client,path,component=component,version=version,props=props)
    return assert_exact_props(page,props)

def assert_version_conflict(client,path,*,stale_version,expected):
    from .inertia import local_url
    response=client.get(local_url(path),headers=request_headers(version=stale_version),follow_redirects=False)
    return assert_location(response,expected)

def assert_mutation_redirect(client,method,path,*,target,data=None,version=None):
    from .inertia import local_url
    if method not in ("POST","PUT","PATCH","DELETE"):raise ValueError("Expected mutation")
    response=client.request(method,local_url(path),json=data,headers=request_headers(version=version),follow_redirects=False)
    return assert_redirect(response,target,mutation=method!="POST")

def assert_validation_bag(page,expected,*,bag=None):
    page=validate_page_envelope(page)
    errors=page["props"].get("errors")
    if bag is not None and isinstance(errors,dict):errors=errors.get(bag)
    if not isinstance(errors,dict) or errors!=expected:raise AssertionError("Unexpected validation errors")
    return page

def assert_navigation_sequence(client,steps,*,version=None):
    from itertools import islice
    steps=tuple(islice(steps,101))
    if len(steps)>100:raise ValueError("Navigation budget exceeded")
    if any(not isinstance(v,dict) or set(v)!={"path","component","props"} for v in steps):raise ValueError("Invalid navigation step")
    return tuple(get_page(client,row["path"],component=row["component"],version=version,props=row["props"]) for row in steps)

def assert_no_sensitive_cache(response):
    values={v.strip().lower() for v in response.headers.get("Cache-Control","").split(",")}
    if "no-store" not in values or "public" in values:raise AssertionError("Sensitive page cache policy")
    return response

def assert_page_contract(response,*,component,version=None,required_props=(),absent_props=(),expected_url=None):
    assert_no_sensitive_cache(response)
    page=strict_page(response,component=component,version=version,required_props=required_props)
    assert_absent_props(page,absent_props)
    return assert_page_url(page,expected_url) if expected_url is not None else page
