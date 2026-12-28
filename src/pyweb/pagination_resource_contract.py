"""Validate page data before assembling a public pagination envelope."""
from itertools import islice
from .pagination_links import page_count, item_bounds, paginated_resource, navigation_links, page_url
from collections.abc import Mapping
from inspect import iscoroutinefunction
from urllib.parse import urlsplit

class PageOutOfRange(ValueError):pass

def _serializer(callback):
    if not callable(callback) or iscoroutinefunction(callback) or iscoroutinefunction(getattr(callback,"__call__",None)):raise TypeError("Expected synchronous serializer")

def _url(url):
    if not isinstance(url,str) or not url or any(c.isspace() or c=="\\" for c in url):raise ValueError("Invalid page URL")
    parts=urlsplit(url)
    if parts.fragment or parts.username is not None or parts.password is not None or not (parts.scheme in ("http","https") and parts.hostname or not parts.scheme and not parts.netloc and parts.path.startswith("/") and not parts.path.startswith("//")):raise ValueError("Invalid page URL")
    page_url(url,1)
    return url

def _rows(items,expected):
    if isinstance(items,(str,bytes,Mapping)):raise ValueError("Invalid page inventory")
    try:rows=tuple(islice(iter(items),expected+1))
    except TypeError:raise ValueError("Invalid page inventory") from None
    if len(rows)!=expected:raise ValueError("Page row count differs from metadata")
    return rows


def checked_resource(items, *, total, page, size, url, serialize, maximum_size=100):
    """Build a resource only when the supplied rows match the declared page."""
    if type(maximum_size) is not int or not 1 <= maximum_size <= 10000:
        raise ValueError("Invalid maximum page size")
    expected=expected_page_rows(total,page,size,maximum_size=maximum_size)
    _serializer(serialize);_url(url)
    navigation_links(url,page,total,size)
    rows=_rows(items,expected)
    from .orm_tools import sync_call
    return paginated_resource(rows, total, page, size, url, lambda item:sync_call(serialize,item))


def expected_page_rows(total,page,size,*,maximum_size=100):
    if type(maximum_size) is not int or not 1<=maximum_size<=10000: raise ValueError('Invalid maximum')
    last=page_count(total,size)
    if type(page) is not int or page<1 or size>maximum_size:raise ValueError("Invalid page")
    if page>last:raise PageOutOfRange("Page outside inventory")
    a,b=item_bounds(total,page,size)
    return 0 if a is None else b-a+1


def checked_page_items(items,*,total,page,size,maximum_size=100):
    return _rows(items,expected_page_rows(total,page,size,maximum_size=maximum_size))


def page_identity_contract(items,identity,**policy):
    _serializer(identity)
    from .orm_tools import sync_call
    rows=checked_page_items(items,**policy);keys=[sync_call(identity,v) for v in rows]
    _require_unique_identities(keys)
    return rows


def page_resource_with_identity(items,*,identity,total,page,size,url,serialize,maximum_size=100):
    rows=page_identity_contract(items,identity,total=total,page=page,size=size,maximum_size=maximum_size)
    return checked_resource(rows,total=total,page=page,size=size,url=url,serialize=serialize,maximum_size=maximum_size)


def page_resource_json(items,*,maximum_bytes=1048576,**options):
    import json
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216: raise ValueError('Invalid JSON budget')
    from .storage_atomic_json_document import document_bytes
    return document_bytes(checked_resource(items,**options),maximum=maximum_bytes)


def page_resource_response(items,**options):
    from starlette.responses import Response
    return Response(page_resource_json(items,**options),media_type='application/json')


def page_resource_private_response(items,**options):
    response=page_resource_response(items,**options);response.headers['Cache-Control']='no-store'
    return response


def page_resource_empty(*,url,size=20,serialize=lambda v:v):
    return checked_resource([],total=0,page=1,size=size,url=url,serialize=serialize)


def page_resource_report(items,*,total,page,size,maximum_size=100):
    rows=checked_page_items(items,total=total,page=page,size=size,maximum_size=maximum_size)
    return {'count':len(rows),'total':total,'page':page,'last_page':page_count(total,size),'has_more':page<page_count(total,size)}


def page_resource_factory(*,size,url,serialize,maximum_size=100):
    expected_page_rows(0,1,size,maximum_size=maximum_size)
    _serializer(serialize);_url(url)
    return lambda items,total,page:checked_resource(items,total=total,page=page,size=size,url=url,serialize=serialize,maximum_size=maximum_size)

def page_parse_integer(value,*,default,maximum):
    if value is None:value=default
    if isinstance(value,str) and value.isascii() and value.isdigit() and len(value)<=12:value=int(value)
    if type(value) is not int or not 1<=value<=maximum:raise ValueError("Invalid page parameter")
    return value

def page_query_options(query,*,default_size=20,maximum_size=100):
    if type(maximum_size) is not int or not 1<=maximum_size<=10000:raise ValueError("Invalid page maximum")
    if hasattr(query,"getlist") and any(len(query.getlist(k))>1 for k in ("page","size")):raise ValueError("Duplicate page parameter")
    return {"page":page_parse_integer(query.get("page"),default=1,maximum=10**12),"size":page_parse_integer(query.get("size"),default=default_size,maximum=maximum_size)}

def page_offset(page,size):
    page=page_parse_integer(page,default=1,maximum=10**12)
    size=page_parse_integer(size,default=20,maximum=10000)
    return (page-1)*size

def page_scoped_fetch(fetch,principal,*,page,size,maximum_size=100):
    from .orm_tools import sync_call
    if principal is None:raise PermissionError("Authentication required")
    normalized=page_query_options({"page":page,"size":size},maximum_size=maximum_size)
    page,size=normalized['page'],normalized['size']
    result=sync_call(fetch,principal,page_offset(page,size),size)
    if not isinstance(result,(tuple,list)) or len(result)!=2:raise ValueError("Expected total and items")
    total,items=result
    return total,checked_page_items(items,total=total,page=page,size=size,maximum_size=maximum_size)

def page_scoped_serialize(items,principal,serialize):
    from .orm_tools import sync_call
    return tuple(sync_call(serialize,principal,item) for item in items)

def page_authorized_resource(fetch,serialize,authorize,principal,*,page,size,url,maximum_size=100):
    from .orm_tools import sync_call
    _serializer(fetch);_serializer(serialize);_serializer(authorize);_url(url)
    if principal is None or sync_call(authorize,principal) is not True:raise PermissionError("Page denied")
    normalized=page_query_options({'page':page,'size':size},maximum_size=maximum_size)
    page,size=normalized['page'],normalized['size']
    total,rows=page_scoped_fetch(fetch,principal,page=page,size=size,maximum_size=maximum_size)
    values=page_scoped_serialize(rows,principal,serialize)
    return checked_resource(values,total=total,page=page,size=size,url=url,serialize=lambda v:v,maximum_size=maximum_size)

def page_scoped_response(*args,maximum_bytes=1048576,**options):
    import json
    from starlette.responses import Response
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216:raise ValueError("Invalid response budget")
    from .storage_atomic_json_document import document_bytes
    raw=document_bytes(page_authorized_resource(*args,**options),maximum=maximum_bytes)
    return Response(raw,media_type="application/json",headers={"Cache-Control":"no-store"})

def page_endpoint(fetch,serialize,authorize,current_user,*,url,default_size=20,maximum_size=100):
    from fastapi import Depends,Request,HTTPException
    if not all(callable(v) for v in (fetch,serialize,authorize,current_user)):raise TypeError("Expected callbacks")
    _serializer(fetch);_serializer(serialize);_serializer(authorize);_url(url)
    page_query_options({},default_size=default_size,maximum_size=maximum_size)
    def endpoint(request:Request,user=Depends(current_user)):
        private={"Cache-Control":"no-store"}
        if user is None:raise HTTPException(401,"Authentication required",headers=private)
        try:options=page_query_options(request.query_params,default_size=default_size,maximum_size=maximum_size)
        except ValueError:raise HTTPException(400,"Invalid pagination",headers=private) from None
        try:return page_scoped_response(fetch,serialize,authorize,user,url=url,maximum_size=maximum_size,**options)
        except PermissionError:raise HTTPException(403,"Page denied",headers=private) from None
        except PageOutOfRange:raise HTTPException(404,"Page not found",headers=private) from None
    return endpoint

def page_install_route(app,path,fetch,serialize,authorize,current_user,**options):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//"):raise ValueError("Invalid path")
    endpoint=page_endpoint(fetch,serialize,authorize,current_user,**options)
    app.add_api_route(path,endpoint,methods=["GET"])
    return endpoint

def page_request_report(query,**options):
    values=page_query_options(query,**options)
    return {**values,"offset":page_offset(**values)}

def page_sequence_metadata(resource):
    if not isinstance(resource,dict) or not isinstance(resource.get('meta'),dict) or not isinstance(resource.get('data'),list): raise ValueError('Invalid resource')
    m=resource['meta']
    if not {'total','current_page','per_page'}<=m.keys():raise ValueError('Missing metadata')
    total,page,size=m['total'],m['current_page'],m['per_page']
    checked_page_items(resource['data'],total=total,page=page,size=size,maximum_size=10000)
    if m.get('last_page')!=page_count(total,size) or (m.get('from'),m.get('to'))!=item_bounds(total,page,size): raise ValueError('Invalid metadata')
    return total,page,size

def page_sequence_validate(resources,*,maximum_pages=100):
    if type(maximum_pages) is not int or not 1<=maximum_pages<=1000: raise ValueError('Invalid page budget')
    rows=tuple(islice(resources,maximum_pages+1))
    if not rows or len(rows)>maximum_pages: raise ValueError('Invalid sequence length')
    meta=[page_sequence_metadata(r) for r in rows]
    total,start,size=meta[0]
    if any(m!=(total,start+i,size) for i,m in enumerate(meta)): raise ValueError('Inconsistent page sequence')
    return rows

def page_sequence_items(resources):
    return tuple(item for page in page_sequence_validate(resources) for item in page['data'])

def page_sequence_identities(resources,identity):
    if not callable(identity): raise TypeError('Expected identity')
    from .orm_tools import sync_call
    keys=tuple(sync_call(identity,x) for x in page_sequence_items(resources))
    _require_unique_identities(keys)
    return keys

def page_sequence_complete(resources):
    rows=page_sequence_validate(resources);total,start,size=page_sequence_metadata(rows[0])
    return start==1 and len(rows)==page_count(total,size)

def page_sequence_bounds(resources):
    rows=page_sequence_validate(resources)
    return rows[0]['meta']['from'],rows[-1]['meta']['to']

def page_sequence_missing(resources):
    rows=page_sequence_validate(resources);total,start,size=page_sequence_metadata(rows[0])
    return {'before':start-1,'after':page_count(total,size)-start-len(rows)+1}

def page_sequence_report(resources,identity):
    rows=page_sequence_validate(resources);keys=page_sequence_identities(rows,identity)
    return {'pages':len(rows),'items':len(keys),'complete':page_sequence_complete(rows),'missing':page_sequence_missing(rows)}

def page_sequence_export(resources,identity):
    rows=page_sequence_validate(resources);page_sequence_identities(rows,identity)
    if not page_sequence_complete(rows): raise ValueError('Incomplete export')
    return page_sequence_items(rows)

def page_sequence_compare(before,after,identity):
    a=set(page_sequence_identities(before,identity));b=set(page_sequence_identities(after,identity))
    return {'added':b-a,'removed':a-b,'retained':a&b}


def _require_unique_identities(keys):
    try:valid=None not in keys and len(set(keys))==len(keys)
    except TypeError:valid=False
    if not valid:raise ValueError("Invalid page identities")
