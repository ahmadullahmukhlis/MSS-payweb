from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
import re

def pagination_links(url,page,per_page,total,*,page_parameter="page",size_parameter="per_page"):
    if any(type(v) is not int for v in (page,per_page,total)) or page<1 or not 1<=per_page<=100 or not 0<=total<2**63:raise ValueError("Invalid pagination")
    if any(not isinstance(p,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",p) for p in (page_parameter,size_parameter)) or page_parameter==size_parameter:raise ValueError("Invalid pagination parameters")
    if not isinstance(url,str) or len(url)>8192 or any(ord(c)<33 or ord(c)==127 or c in '<>"\\' for c in url):raise ValueError("Invalid trusted URL")
    parts=urlsplit(url)
    if parts.scheme not in ("https","http") or not parts.hostname or parts.username is not None or parts.password is not None or parts.fragment or parts.port==0:raise ValueError("Invalid trusted URL")
    last=max(1,(total+per_page-1)//per_page)
    if page>last:raise ValueError("Page outside range")
    query=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True,max_num_fields=256) if k not in (page_parameter,size_parameter)]
    def link(number,rel):
        target=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query+[(page_parameter,number),(size_parameter,per_page)]),""))
        return f'<{target}>; rel="{rel}"'
    links=[link(1,"first"),link(last,"last")]
    if page>1:links.append(link(page-1,"prev"))
    if page<last:links.append(link(page+1,"next"))
    return ", ".join(links)

def pagination_bounds(page,per_page,total):
    pagination_links("https://example.invalid/items",page,per_page,total)
    return {"page":page,"per_page":per_page,"total":total,"last":max(1,(total+per_page-1)//per_page),"offset":(page-1)*per_page}

def pagination_expected_count(page,per_page,total):
    bounds=pagination_bounds(page,per_page,total)
    return min(per_page,max(0,total-bounds["offset"]))

def pagination_slice(records,page,per_page):
    from itertools import islice
    if type(page) is not int or not 1<=page<=100000 or type(per_page) is not int or not 1<=per_page<=100:raise ValueError("Invalid page")
    offset=(page-1)*per_page
    if offset>1000000:raise ValueError("Offset budget exceeded")
    return tuple(islice(records,offset,offset+per_page))

def pagination_document(data,page,per_page,total):
    from itertools import islice
    bounds=pagination_bounds(page,per_page,total);rows=tuple(islice(data,per_page+1))
    if len(rows)!=pagination_expected_count(page,per_page,total):raise ValueError("Page row count mismatch")
    return {"data":list(rows),"meta":{**bounds,"from":bounds["offset"]+1 if rows else None,"to":bounds["offset"]+len(rows) if rows else None}}

def pagination_response(data,url,page,per_page,total,**options):
    from fastapi.encoders import jsonable_encoder
    from starlette.responses import JSONResponse
    doc=pagination_document(data,page,per_page,total)
    return JSONResponse(jsonable_encoder(doc),headers={"Link":pagination_links(url,page,per_page,total,**options),"Cache-Control":"no-store"})

def pagination_allowed_query(url,allowed):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or len(allowed)>100:raise ValueError("Invalid query policy")
    pagination_links(url,1,1,0)
    parts=urlsplit(url);rows=parse_qsl(parts.query,keep_blank_values=True,max_num_fields=256)
    return urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode([(k,v) for k,v in rows if k in allowed]),""))

def pagination_page_url(url,page,per_page,*,page_parameter="page",size_parameter="per_page"):
    pagination_links(url,1,per_page,0,page_parameter=page_parameter,size_parameter=size_parameter)
    if type(page) is not int or not 1<=page<2**63:raise ValueError("Invalid page")
    parts=urlsplit(url);rows=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True,max_num_fields=256) if k not in (page_parameter,size_parameter)]
    return urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode([*rows,(page_parameter,page),(size_parameter,per_page)]),""))

def pagination_navigation(url,page,per_page,total,**options):
    b=pagination_bounds(page,per_page,total)
    pages={"first":1,"last":b["last"],"prev":page-1 if page>1 else None,"next":page+1 if page<b["last"] else None}
    return {k:pagination_page_url(url,v,per_page,**options) if v is not None else None for k,v in pages.items()}

def pagination_authorized_response(data,url,page,per_page,total,*,actor,authorize,**options):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,page,per_page) is not True:raise PermissionError("Pagination denied")
    return pagination_response(data,url,page,per_page,total,**options)

def pagination_query_service(url,load,count,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(load) or not callable(count) or type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid page service")
    def execute(session,page,per_page):
        if type(per_page) is not int or not 1<=per_page<=maximum:raise ValueError("Invalid page size")
        total=sync_call(count,session);b=pagination_bounds(page,per_page,total)
        return pagination_response(sync_call(load,session,b["offset"],per_page),url,page,per_page,total)
    return execute
