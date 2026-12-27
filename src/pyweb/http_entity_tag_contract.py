import re

_TAG=re.compile(r'(W/)?"([!#-~\x80-\xff]*)"')

def etag_parse(value):
    if not isinstance(value,str) or len(value)>8192:raise ValueError("Invalid entity tag")
    m=_TAG.fullmatch(value)
    if not m: raise ValueError('Invalid entity tag')
    return bool(m[1]),m[2]


def etag_format(value,weak=False):
    if not isinstance(value,str) or type(weak) is not bool:raise ValueError('Invalid tag format')
    tag=('W/' if weak else '')+'"'+value+'"'
    etag_parse(tag)
    return tag


def etag_weak_equal(a,b):
    return etag_parse(a)[1]==etag_parse(b)[1]


def etag_strong_equal(a,b):
    x,y=etag_parse(a),etag_parse(b)
    return not x[0] and not y[0] and x[1]==y[1]


def etag_list(value):
    if not isinstance(value,str) or len(value)>8192 or any(ord(c)<32 and c!='\t' or ord(c)==127 or ord(c)>255 for c in value):raise ValueError('Invalid tag list')
    if value.strip(' \t')=='*': return ['*']
    result=[]
    while value.strip(' \t'):
        value=value.lstrip(' \t')
        match=_TAG.match(value)
        if not match: raise ValueError('Invalid tag list')
        if len(result)>=128:raise ValueError('Too many entity tags')
        result.append(match[0]); value=value[match.end():].lstrip(' \t')
        if not value: break
        if not value.startswith(',') or not value[1:].strip(' \t'): raise ValueError('Invalid separator')
        value=value[1:]
    if not result: raise ValueError('Empty tag list')
    return result


def etag_if_match(header,current):
    tags=etag_list(header)
    return current is not None and (tags==['*'] or any(etag_strong_equal(t,current) for t in tags))


def etag_if_none_match(header,current):
    tags=etag_list(header)
    return current is None or (tags!=['*'] and not any(etag_weak_equal(t,current) for t in tags))


def etag_is_weak(value):
    return etag_parse(value)[0]


def etag_weaken(value):
    return etag_format(etag_parse(value)[1],True)


def etag_precondition_status(method,current,if_match=None,if_none_match=None):
    if if_match is not None and not etag_if_match(if_match,current): return 412
    if if_none_match is not None and not etag_if_none_match(if_none_match,current): return 304 if method.upper() in {'GET','HEAD'} else 412
    return None

def etag_bytes(content,*,weak=False):
    import hashlib
    if not isinstance(content,bytes):raise TypeError("Expected bytes")
    return etag_format(hashlib.sha256(content).hexdigest(),weak)

def etag_response(response,tag):
    etag_parse(tag)
    response.headers["ETag"]=tag
    return response

def etag_from_headers(headers):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000:raise ValueError("Header budget exceeded")
    values=[v.decode("latin-1") for k,v in rows if k.lower()==b"etag"]
    if len(values)>1:raise ValueError("Ambiguous ETag")
    if not values:return None
    etag_parse(values[0])
    return values[0]

def etag_conditional_response(method,tag,*,if_match=None,if_none_match=None):
    from starlette.responses import Response
    etag_parse(tag)
    status=etag_precondition_status(method,tag,if_match,if_none_match)
    return None if status is None else Response(status_code=status,headers={"ETag":tag})

def etag_require_strong(tag):
    if etag_is_weak(tag):raise ValueError("Strong ETag required")
    return tag
