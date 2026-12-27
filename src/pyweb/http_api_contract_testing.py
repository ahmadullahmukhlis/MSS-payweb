from pydantic import BaseModel

def assert_response(response,schema,*,status=200):
    if not isinstance(schema,type) or not issubclass(schema,BaseModel):raise TypeError("Expected Pydantic schema")
    assert response.status_code==status,f"Unexpected status: {response.status_code}"
    media=response.headers.get("content-type","").split(";")[0].strip().lower()
    assert media=="application/json" or media.endswith("+json"),"Expected JSON response"
    return schema.model_validate(response.json(),strict=True)

def assert_private_response(response):
    directives={part.strip().lower() for part in response.headers.get("cache-control","").split(",")}
    assert "no-store" in directives,"Sensitive response must not be stored"
    assert "public" not in directives,"Sensitive response cannot be public"

def assert_response_headers(response,expected):
    for key,value in expected.items():
        assert response.headers.get(key)==value,'Unexpected response header'
    return response

def assert_response_no_headers(response,*names):
    assert not any(n in response.headers for n in names),'Unexpected header'
    return response

def assert_response_empty(response,*,status=204):
    assert response.status_code==status,'Unexpected status'
    assert not response.content,'Expected empty response'
    return response

def assert_response_json_object(response):
    media=response.headers.get('content-type','').split(';')[0].strip().lower()
    assert media=='application/json' or media.endswith('+json'),'Expected JSON'
    value=response.json();assert isinstance(value,dict),'Expected object'
    return value

def assert_response_json_keys(response,required,*,optional=()):
    value=assert_response_json_object(response)
    assert set(required)<=value.keys()<=set(required)|set(optional),'Unexpected JSON keys'
    return value

def assert_response_json_subset(response,expected):
    value=assert_response_json_object(response)
    assert all(k in value and type(value[k]) is type(v) and value[k]==v for k,v in expected.items()),'Unexpected JSON values'
    return value

def assert_response_location(response,expected,*,status=201):
    assert response.status_code==status,'Unexpected status'
    assert response.headers.get('location')==expected,'Unexpected location'
    return response

def assert_response_etag(response,expected,*,weak=False):
    tag=response.headers.get('etag')
    assert tag==expected and isinstance(tag,str) and tag.startswith('W/"' if weak else '"') and tag.endswith('"'),'Unexpected entity tag'
    return tag

def assert_response_cookie_flags(response,name,*,secure=True,http_only=True):
    from http.cookies import SimpleCookie
    matches=[]
    for raw in response.headers.get_list('set-cookie'):
        c=SimpleCookie();c.load(raw)
        if name in c: matches.append(c[name])
    assert len(matches)==1,'Expected one cookie'
    assert bool(matches[0]['secure'])==secure and bool(matches[0]['httponly'])==http_only,'Unexpected cookie flags'
    return matches[0].key

def assert_response_schema_list(response,schema,*,status=200,maximum=1000):
    assert response.status_code==status,'Unexpected status'
    media=response.headers.get('content-type','').split(';')[0].strip().lower();assert media=='application/json' or media.endswith('+json'),'Expected JSON'
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or type(maximum) is not int or not 0<=maximum<=10000: raise ValueError('Invalid list contract')
    values=response.json();assert isinstance(values,list) and len(values)<=maximum,'Unexpected collection'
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
