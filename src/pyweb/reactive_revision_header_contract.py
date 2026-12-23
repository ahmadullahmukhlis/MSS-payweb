"""Parse a canonical component revision tag before compare-and-swap actions."""
import re
from fastapi import HTTPException
from .reactive_component_state_revision import require_revision

def revision_tag(revision):
    if type(revision) is not int or not 0<=revision<2**63-1:
        raise ValueError("Invalid component revision")
    return '"rev-'+str(revision)+'"'

def require_revision_header(values,actual):
    if not isinstance(values,(list,tuple)) or not values:
        raise HTTPException(428,"Component revision required")
    if len(values)!=1 or not isinstance(values[0],str) or len(values[0])>25:
        raise HTTPException(400,"Invalid component revision header")
    match=re.fullmatch(r'"rev-(0|[1-9][0-9]{0,18})"',values[0])
    if not match or int(match.group(1))>=2**63-1:
        raise HTTPException(400,"Invalid component revision header")
    if type(actual) is not int or not 0<=actual<2**63-1:
        raise HTTPException(422,"Invalid revision")
    return require_revision(int(match.group(1)),actual)

def parse_revision_tag(value):
    if not isinstance(value,str) or len(value)>25: raise ValueError("Invalid revision tag")
    match=re.fullmatch(r'"rev-(0|[1-9][0-9]{0,18})"',value)
    if not match: raise ValueError("Invalid revision tag")
    revision=int(match.group(1))
    revision_tag(revision)
    return revision

def revision_header_values(headers,*,name='if-match'):
    if not isinstance(name,str) or name.lower() not in ("if-match","etag"): raise ValueError("Invalid header name")
    key=name.lower().encode("ascii")
    return tuple(v.decode("ascii") for k,v in headers if k.lower()==key)

def revision_matches(value,actual):
    revision_tag(actual)
    return parse_revision_tag(value)==actual

def revision_next(actual):
    revision_tag(actual)
    revision_tag(actual+1)
    return actual+1

def revision_response_headers(actual):
    return {"ETag":revision_tag(actual),"Cache-Control":"no-store"}

def attach_revision(response,actual):
    response.headers.update(revision_response_headers(actual))
    return response

def revision_conflict_response(actual):
    from starlette.responses import Response
    return Response(status_code=412,headers=revision_response_headers(actual))

def revision_scope_require(scope,actual):
    try: values=revision_header_values(scope.get("headers",()))
    except (UnicodeDecodeError,AttributeError): raise HTTPException(400,"Invalid component revision header") from None
    return require_revision_header(values,actual)

def revision_inventory(tags,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    rows=tuple(islice(tags,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many revision tags")
    return tuple(parse_revision_tag(v) for v in rows)

def revision_compare(left,right):
    a,b=map(parse_revision_tag,(left,right))
    return (a>b)-(a<b)
