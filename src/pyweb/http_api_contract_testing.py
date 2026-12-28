from pydantic import BaseModel

def assert_response(response,schema,*,status=200):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError("Expected Pydantic schema")
    if not (response.status_code==status): raise AssertionError(f"Unexpected status: {response.status_code}")
    media=response.headers.get("content-type","").split(";")[0].strip().lower()
    if not (media=="application/json" or media.endswith("+json")): raise AssertionError("Expected JSON response")
    return schema.model_validate(response.json(),strict=True)

def assert_private_response(response):
    directives={part.strip().lower() for part in response.headers.get("cache-control","").split(",")}
    if not ("no-store" in directives): raise AssertionError("Sensitive response must not be stored")
    if not ("public" not in directives): raise AssertionError("Sensitive response cannot be public")

def assert_response_headers(response,expected):
    for key,value in expected.items():
        if not (response.headers.get(key)==value): raise AssertionError('Unexpected response header')
    return response

def assert_response_no_headers(response,*names):
    if not (not any(n in response.headers for n in names)): raise AssertionError('Unexpected header')
    return response

def assert_response_empty(response,*,status=204):
    if not (response.status_code==status): raise AssertionError('Unexpected status')
    if not (not response.content): raise AssertionError('Expected empty response')
    return response

def assert_response_json_object(response):
    media=response.headers.get('content-type','').split(';')[0].strip().lower()
    if not (media=='application/json' or media.endswith('+json')): raise AssertionError('Expected JSON')
    value=response.json()
    if not (isinstance(value,dict)): raise AssertionError('Expected object')
    return value

def assert_response_json_keys(response,required,*,optional=()):
    value=assert_response_json_object(response)
    if not (set(required)<=value.keys()<=set(required)|set(optional)): raise AssertionError('Unexpected JSON keys')
    return value

def assert_response_json_subset(response,expected):
    value=assert_response_json_object(response)
    if not (all(k in value and type(value[k]) is type(v) and value[k]==v for k,v in expected.items())): raise AssertionError('Unexpected JSON values')
    return value

def assert_response_location(response,expected,*,status=201):
    if not (response.status_code==status): raise AssertionError('Unexpected status')
    if not (response.headers.get('location')==expected): raise AssertionError('Unexpected location')
    return response

def assert_response_etag(response,expected,*,weak=False):
    tag=response.headers.get('etag')
    if not (tag==expected and isinstance(tag,str) and tag.startswith('W/"' if weak else '"') and tag.endswith('"')): raise AssertionError('Unexpected entity tag')
    return tag

def assert_response_cookie_flags(response,name,*,secure=True,http_only=True):
    from http.cookies import SimpleCookie
    matches=[]
    for raw in response.headers.get_list('set-cookie'):
        c=SimpleCookie();c.load(raw)
        if name in c: matches.append(c[name])
    if not (len(matches)==1): raise AssertionError('Expected one cookie')
    if not (bool(matches[0]['secure'])==secure and bool(matches[0]['httponly'])==http_only): raise AssertionError('Unexpected cookie flags')
    return matches[0].key

def assert_response_schema_list(response,schema,*,status=200,maximum=1000):
    if not (response.status_code==status): raise AssertionError('Unexpected status')
    media=response.headers.get('content-type','').split(';')[0].strip().lower()
    if not (media=='application/json' or media.endswith('+json')): raise AssertionError('Expected JSON')
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or type(maximum) is not int or not 0<=maximum<=10000: raise ValueError('Invalid list contract')
    values=response.json()
    if not (isinstance(values,list) and len(values)<=maximum): raise AssertionError('Unexpected collection')
    return tuple(schema.model_validate(v,strict=True) for v in values)

def assert_response_json_exact(response,expected):
    value=assert_response_json_object(response)
    from .storage_atomic_json_document import document_bytes
    if document_bytes(value)!=document_bytes(expected):raise AssertionError("Unexpected JSON document")
    return value

def assert_response_json_count(response,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    value=response.json()
    if not isinstance(value,list) or len(value)!=count:raise AssertionError("Unexpected collection count")
    return value

def assert_response_content_length(response):
    rows=response.headers.get_list("content-length")
    if len(rows)!=1 or not rows[0].isascii() or not rows[0].isdigit() or len(rows[0])>20 or int(rows[0])!=len(response.content):raise AssertionError("Content-Length mismatch")
    return response

def assert_response_digest(response):
    from .http_content_digest_sha256 import digest_matches
    rows=response.headers.get_list("content-digest")
    if len(rows)!=1 or not digest_matches(response.content,rows[0]):raise AssertionError("Content digest mismatch")
    return response

def assert_response_status_in(response,statuses):
    if not isinstance(statuses,(tuple,list,set,frozenset)) or not 1<=len(statuses)<=500 or any(type(v) is not int or not 100<=v<=599 for v in statuses):raise ValueError("Invalid statuses")
    if response.status_code not in statuses:raise AssertionError("Unexpected status")
    return response
