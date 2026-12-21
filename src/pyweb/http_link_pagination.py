from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def pagination_links(url: str, page: int, last_page: int):
    if type(page) is not int or type(last_page) is not int or not 1<=page<=last_page:
        raise ValueError("Invalid page")
    if not isinstance(url,str) or any(ord(c)<32 or ord(c)==127 or c in '<>"\\' for c in url):
        raise ValueError("Invalid URL")
    parts=urlsplit(url)
    if parts.scheme not in ("http","https") or not parts.hostname or parts.username is not None or parts.password is not None:
        raise ValueError("Absolute HTTP URL required")
    pairs=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if k!="page"]
    def link(number,rel):
        target=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(pairs+[("page",number)]),""))
        return f'<{target}>; rel="{rel}"'
    links=[link(1,"first")]
    if page>1: links.append(link(page-1,"prev"))
    if page<last_page: links.append(link(page+1,"next"))
    links.append(link(last_page,"last"))
    return ", ".join(links)


def page_url(url,page,*,parameter='page'):
    import re
    if type(page) is not int or not 1<=page<=2**31-1 or not isinstance(parameter,str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]{0,63}',parameter): raise ValueError('Invalid page')
    if not isinstance(url,str) or len(url)>8192 or any(not 33<=ord(c)<=126 or c in '<>"\\' for c in url): raise ValueError('Invalid URL')
    p=urlsplit(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username is not None or p.password is not None or p.port==0 or p.netloc.endswith(':'): raise ValueError('Invalid origin')
    q=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True,max_num_fields=1000) if k!=parameter]
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode([*q,(parameter,page)]),''))


def page_relations(page,last_page):
    if type(page) is not int or type(last_page) is not int or not 1<=page<=last_page<=2**31-1: raise ValueError('Invalid pages')
    return {'first':1,**({'prev':page-1} if page>1 else {}),**({'next':page+1} if page<last_page else {}),'last':last_page}


def page_link_map(url,page,last_page,*,parameter='page'):
    return {rel:page_url(url,n,parameter=parameter) for rel,n in page_relations(page,last_page).items()}


def page_link_header(url,page,last_page,*,parameter='page'):
    return ', '.join(f'<{target}>; rel="{rel}"' for rel,target in page_link_map(url,page,last_page,parameter=parameter).items())


def page_metadata(total,per_page,page=1):
    if any(type(v) is not int for v in (total,per_page,page)) or total<0 or not 1<=per_page<=10000: raise ValueError('Invalid pagination')
    last=max(1,-(-total//per_page));page_relations(page,last)
    return {'total':total,'per_page':per_page,'current_page':page,'last_page':last,'from':(page-1)*per_page+1 if total else None,'to':min(total,page*per_page) if total else None}


def paginated_headers(url,total,per_page,page=1,*,parameter='page'):
    row=page_metadata(total,per_page,page)
    return {'Link':page_link_header(url,page,row['last_page'],parameter=parameter),'X-Total-Count':str(total)}


def apply_pagination_headers(response,url,total,per_page,page=1,*,parameter='page'):
    for k,v in paginated_headers(url,total,per_page,page,parameter=parameter).items(): response.headers[k]=v
    return response


def page_window(page,last_page,*,radius=2):
    page_relations(page,last_page)
    if type(radius) is not int or not 0<=radius<=100: raise ValueError('Invalid radius')
    return tuple(range(max(1,page-radius),min(last_page,page+radius)+1))


def page_navigation(url,page,last_page,*,radius=2,parameter='page'):
    return tuple({'page':n,'url':page_url(url,n,parameter=parameter),'active':n==page} for n in page_window(page,last_page,radius=radius))


def page_slice(items,page,per_page):
    if not isinstance(items,(list,tuple)) or len(items)>100000: raise ValueError('Invalid inventory')
    metadata=page_metadata(len(items),per_page,page);start=(page-1)*per_page
    return {'data':list(items[start:start+per_page]),**metadata}

def pagination_page_count(total,per_page):
    return page_metadata(total,per_page)["last_page"]

def pagination_bounds(total,per_page,page=1):
    meta=page_metadata(total,per_page,page)
    start=(page-1)*per_page
    return start,min(total,start+per_page)

def pagination_query(params,*,default_size=20,maximum_size=100):
    from .api_request_query_allowlist import int_parameter
    if type(default_size) is not int or type(maximum_size) is not int or not 1<=default_size<=maximum_size<=10000: raise ValueError("Invalid page policy")
    return {"page":int_parameter(params,"page",1,minimum=1),"per_page":int_parameter(params,"per_page",default_size,minimum=1,maximum=maximum_size)}

def pagination_dependency(*,default_size=20,maximum_size=100):
    from fastapi import Request
    from starlette.datastructures import QueryParams
    pagination_query(QueryParams(),default_size=default_size,maximum_size=maximum_size)
    def dependency(request:Request):
        return pagination_query(request.query_params,default_size=default_size,maximum_size=maximum_size)
    return dependency

def pagination_page_for_item(total,per_page,position):
    page_metadata(total,per_page)
    if type(position) is not int or not 1<=position<=total: raise ValueError("Invalid item position")
    return (position-1)//per_page+1

def pagination_links_document(url,total,per_page,page=1):
    meta=page_metadata(total,per_page,page)
    links=page_link_map(url,page,meta["last_page"])
    return {key:links.get(key) for key in ("first","prev","next","last")}

def pagination_validate_rows(rows,total,per_page,page=1):
    if not isinstance(rows,(list,tuple)): raise TypeError("Expected page rows")
    start,end=pagination_bounds(total,per_page,page)
    if len(rows)!=end-start: raise ValueError("Page row count mismatch")
    return list(rows)

def pagination_document(rows,url,total,per_page,page=1):
    data=pagination_validate_rows(rows,total,per_page,page)
    return {"data":data,"meta":page_metadata(total,per_page,page),"links":pagination_links_document(url,total,per_page,page)}

def pagination_json_response(rows,url,total,per_page,page=1):
    from starlette.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    response=JSONResponse(jsonable_encoder(pagination_document(rows,url,total,per_page,page)))
    return apply_pagination_headers(response,url,total,per_page,page)

def pagination_collection_response(items,url,page=1,per_page=20):
    row=page_slice(items,page,per_page)
    return pagination_json_response(row["data"],url,row["total"],per_page,page)
