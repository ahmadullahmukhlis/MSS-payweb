def assert_component(response,*,status=200,contains=()):
    if response.status_code!=status:raise AssertionError("Unexpected component status")
    if "no-store" not in {v.strip().lower() for v in response.headers.get("Cache-Control","").split(",")}:raise AssertionError("Missing no-store")
    if status!=200:return response
    payload=response.json()
    if not isinstance(payload,dict) or not isinstance(payload.get("html"),str):raise AssertionError("Invalid component envelope")
    if any(fragment not in payload["html"] for fragment in contains):raise AssertionError("Missing expected fragment")
    return payload["html"]

def component_payload(response,*,maximum_bytes=1048576):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=10485760:
        raise ValueError("Invalid response budget")
    if response.status_code!=200: raise AssertionError("Unexpected component status")
    if len(response.content)>maximum_bytes: raise AssertionError("Component response too large")
    try: payload=response.json()
    except ValueError: raise AssertionError("Invalid component JSON") from None
    if not isinstance(payload,dict) or not isinstance(payload.get("html"),str):
        raise AssertionError("Invalid component envelope")
    return payload

def assert_component_exact_fields(response,fields=("html",)):
    if not isinstance(fields,(tuple,list)) or not fields or len(set(fields))!=len(fields):
        raise ValueError("Invalid fields")
    payload=component_payload(response)
    if set(payload)!=set(fields): raise AssertionError("Unexpected component fields")
    return payload

def assert_component_secure(response):
    headers=response.headers
    if "no-store" not in {v.strip().lower() for v in headers.get("cache-control","").split(",")} or headers.get("x-content-type-options","").lower()!="nosniff":
        raise AssertionError("Missing component security headers")
    return response

def assert_component_no_fragments(response,fragments):
    html=assert_component(response)
    if not isinstance(fragments,(tuple,list)) or any(not isinstance(v,str) or not v for v in fragments): raise ValueError("Invalid fragments")
    if any(v in html for v in fragments): raise AssertionError("Unexpected HTML fragment")
    return html

def assert_component_escaped(response,text):
    from html import escape
    if not isinstance(text,str) or escape(text,quote=True)==text: raise ValueError("Expected escapable text")
    html=assert_component(response)
    # Jinja and html.escape may emit different valid encodings of apostrophes.
    expected=escape(text,quote=True)
    candidates={expected,expected.replace("&#x27;","&#39;").replace("&quot;","&#34;")}
    if text in html or not any(v in html for v in candidates): raise AssertionError("Expected escaped text")
    return html

def assert_component_changed(before,after):
    a,b=map(assert_component,(before,after))
    if a==b: raise AssertionError("Component did not change")
    return b

def assert_component_unchanged(before,after):
    a,b=map(assert_component,(before,after))
    if a!=b: raise AssertionError("Unexpected component change")
    return b

def assert_component_revision(response,revision):
    if type(revision) is not int or revision<0: raise ValueError("Invalid revision")
    if response.headers.get("etag")!=f'"rev-{revision}"': raise AssertionError("Unexpected revision")
    return assert_component(response)

def assert_component_error(response,status,*,forbidden=()):
    if type(status) is not int or not 400<=status<=599 or not isinstance(forbidden,(tuple,list)) or any(not isinstance(v,str) or not v for v in forbidden):
        raise ValueError("Invalid error assertion")
    assert_component(response,status=status)
    if any(v in response.text for v in forbidden): raise AssertionError("Sensitive error detail")
    return response

def assert_component_transition(before,after,*,removed=(),added=()):
    a=assert_component(before,contains=removed);b=assert_component(after,contains=added)
    if any(v in b for v in removed) or any(v in a for v in added):
        raise AssertionError("Unexpected component transition")
    return b
