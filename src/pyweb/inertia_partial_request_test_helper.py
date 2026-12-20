from .inertia import key
def partial_headers(component,*,only=(),exclude=(),reset=(),version=None):
    if not isinstance(component,str) or not component or len(component)>200 or any(ord(c)<32 or ord(c)>126 for c in component):raise ValueError("Invalid component")
    headers={"X-Inertia":"true","X-Inertia-Partial-Component":component}
    for name,values in (("X-Inertia-Partial-Data",only),("X-Inertia-Partial-Except",exclude),("X-Inertia-Reset",reset)):
        values=tuple(values)
        if any(not key(v) for v in values):raise ValueError("Invalid prop key")
        if values:headers[name]=",".join(dict.fromkeys(values))
    if version is not None:headers["X-Inertia-Version"]=str(version)
    return headers

def validate_prop_names(values):
    from itertools import islice
    if isinstance(values,str):
        raise ValueError("Expected prop names")
    names=tuple(islice(values,101))
    if len(names)>100 or any(not key(n) for n in names):
        raise ValueError("Invalid partial prop names")
    return tuple(dict.fromkeys(names))

def validate_version(version):
    if not isinstance(version,str) or not 1<=len(version)<=256 or any(not 33<=ord(c)<=126 for c in version):
        raise ValueError("Invalid asset version")
    return version

def checked_headers(component,*,only=(),exclude=(),reset=(),version=None):
    only,exclude,reset=map(validate_prop_names,(only,exclude,reset))
    if set(only)&set(exclude):
        raise ValueError("Conflicting partial selection")
    return partial_headers(component,only=only,exclude=exclude,reset=reset,version=None if version is None else validate_version(version))

def only_headers(component,fields,*,version=None):
    names=validate_prop_names(fields)
    if not names:
        raise ValueError("Empty partial selection")
    return checked_headers(component,only=names,version=version)

def exclude_headers(component,fields,*,version=None):
    names=validate_prop_names(fields)
    if not names:
        raise ValueError("Empty exclusion selection")
    return checked_headers(component,exclude=names,version=version)

def reset_headers(component,fields,*,version=None):
    names=validate_prop_names(fields)
    if not names:
        raise ValueError("Empty reset selection")
    return checked_headers(component,reset=names,version=version)

def read_page(response):
    import json
    if response.headers.get("x-inertia")!="true":
        raise AssertionError("Expected Inertia response")
    page=json.loads(response.body)
    if not isinstance(page,dict) or not isinstance(page.get("component"),str) or not isinstance(page.get("props"),dict):
        raise AssertionError("Invalid page response")
    return page

def assert_props(response,*,required=(),excluded=()):
    props=read_page(response)["props"]
    if not set(validate_prop_names(required))<=props.keys() or set(validate_prop_names(excluded))&props.keys():
        raise AssertionError("Unexpected prop selection")
    return props

def assert_component(response,component):
    if read_page(response)["component"]!=component:
        raise AssertionError("Unexpected component")
    return response

def partial_report(response,component,*,required=(),excluded=()):
    assert_component(response,component)
    props=assert_props(response,required=required,excluded=excluded)
    return {"component":component,"keys":tuple(sorted(props)),"count":len(props)}
