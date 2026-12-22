from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
from math import ceil

def page_url(url,page,parameter="page"):
    if type(page) is not int or not 1<=page<2**63:raise ValueError("Invalid page")
    if not isinstance(parameter,str) or not parameter or len(parameter)>80 or not parameter.isascii() or not parameter.replace("_","").isalnum():raise ValueError("Invalid page parameter")
    if not isinstance(url,str) or len(url)>8192 or any(ord(c)<32 or ord(c)==127 for c in url):raise ValueError("Invalid URL")
    parts=urlsplit(url)
    pairs=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if k!=parameter]
    return urlunsplit(parts._replace(query=urlencode(pairs+[(parameter,page)])))

def page_count(total,size):
    if type(total) is not int or total<0 or type(size) is not int or size<1:raise ValueError("Invalid totals")
    return max(1,(total+size-1)//size)

def page_offset(page,size):
    if type(page) is not int or page<1:raise ValueError("Invalid page")
    page_count(0,size)
    return (page-1)*size

def item_bounds(total,page,size):
    offset=page_offset(page,size);page_count(total,size)
    return (offset+1,min(offset+size,total)) if offset<total else (None,None)

def previous_page(page):
    page_offset(page,1)
    return page-1 if page>1 else None

def next_page(page,total,size):
    page_offset(page,size)
    return page+1 if page<page_count(total,size) else None

def page_window(page,last,radius=2):
    if type(radius) is not int or not 0<=radius<=20 or type(page) is not int or type(last) is not int or not 1<=page<=last<2**63:raise ValueError("Invalid window")
    return list(range(max(1,page-radius),min(last,page+radius)+1))

def numbered_links(url,page,last,radius=2,*,parameter='page'):
    return [{"page":n,"url":page_url(url,n,parameter),"active":n==page} for n in page_window(page,last,radius)]

def pagination_meta(total,page,size):
    first,last=item_bounds(total,page,size)
    return {"total":total,"current_page":page,"per_page":size,"last_page":page_count(total,size),"from":first,"to":last}

def navigation_links(url,page,total,size,*,parameter='page'):
    last=page_count(total,size);prev=previous_page(page);nxt=next_page(page,total,size)
    return {"first":page_url(url,1,parameter),"last":page_url(url,last,parameter),"prev":page_url(url,prev,parameter) if prev else None,"next":page_url(url,nxt,parameter) if nxt else None}

def link_header(links):
    entries=[]
    for rel,url in links.items():
        if url is None:continue
        if rel not in ("first","last","prev","next") or any(c in url for c in "<>\r\n"):raise ValueError("Invalid link")
        entries.append(f'<{url}>; rel="{rel}"')
    return ", ".join(entries)

def paginated_resource(items,total,page,size,url,serialize,*,parameter='page'):
    return {"data":[serialize(item) for item in items],"meta":pagination_meta(total,page,size),"links":navigation_links(url,page,total,size,parameter=parameter)}


def clamp_page(page,total,size):
    page_offset(page,size)
    return min(page,page_count(total,size))

def page_exists(page,total,size):
    page_offset(page,size)
    return page<=page_count(total,size)

def remaining_items(total,page,size):
    offset=page_offset(page,size)
    page_count(total,size)
    return max(0,total-offset-size)

def preceding_items(total,page,size):
    page_count(total,size)
    return min(total,page_offset(page,size))

def page_for_item(index,total,size):
    page_count(total,size)
    if type(index) is not int or not 1<=index<=total:raise ValueError("Invalid item index")
    return (index-1)//size+1

def page_query_value(values,parameter="page",default=1):
    page_offset(default,1)
    found=[value for key,value in values if key==parameter]
    if not found:return default
    if len(found)!=1 or not isinstance(found[0],str) or not found[0].isascii() or not found[0].isdigit() or len(found[0])>12:
        raise ValueError("Invalid page parameter")
    page=int(found[0])
    page_offset(page,1)
    return page

def without_page_query(url,parameter="page"):
    parts=urlsplit(url)
    pairs=[(k,v) for k,v in parse_qsl(parts.query,keep_blank_values=True) if k!=parameter]
    return urlunsplit(parts._replace(query=urlencode(pairs)))

def compact_page_numbers(page,last,radius=2):
    page_offset(page,1)
    page_offset(last,1)
    numbers=sorted({1,last,*page_window(page,last,radius)})
    result=[]
    for number in numbers:
        if result and number-result[-1]>1:result.append(None)
        result.append(number)
    return result

def simple_navigation(url,page,has_more,parameter="page"):
    page_offset(page,1)
    if type(has_more) is not bool:raise ValueError("Invalid continuation flag")
    return {"prev":page_url(url,page-1,parameter) if page>1 else None,
            "next":page_url(url,page+1,parameter) if has_more else None}

def bounded_page(items,size):
    from itertools import islice
    page_count(0,size)
    if size>1000:raise ValueError("Page size exceeds budget")
    rows=list(islice(items,size+1))
    return rows[:size],len(rows)>size

def cursor_url(url,cursor,parameter='cursor'):
    if not isinstance(url,str) or len(url)>8192 or any(ord(c)<32 or ord(c)==127 for c in url): raise ValueError('Invalid URL')
    if not isinstance(parameter,str) or not parameter or len(parameter)>80 or not parameter.isascii() or not parameter.replace('_','').isalnum(): raise ValueError('Invalid cursor parameter')
    if cursor is not None and (not isinstance(cursor,str) or not 1<=len(cursor)<=4096 or any(ord(c)<32 or ord(c)==127 for c in cursor)): raise ValueError('Invalid cursor')
    p=urlsplit(url)
    pairs=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True,max_num_fields=500) if k!=parameter]
    if cursor is not None: pairs.append((parameter,cursor))
    return urlunsplit(p._replace(query=urlencode(pairs)))

def without_cursor_query(url,parameter='cursor'):
    return cursor_url(url,None,parameter)

def cursor_query_value(values,parameter='cursor'):
    found=[v for k,v in values if k==parameter]
    if not found: return None
    if len(found)!=1: raise ValueError('Duplicate cursor')
    cursor_url('/',found[0],parameter)
    if found[0] is None: raise ValueError('Invalid cursor')
    return found[0]

def cursor_navigation(url,*,previous=None,next_cursor=None,parameter='cursor'):
    return {'first':cursor_url(url,None,parameter),'prev':cursor_url(url,previous,parameter) if previous is not None else None,'next':cursor_url(url,next_cursor,parameter) if next_cursor is not None else None}

def cursor_metadata(size,*,previous=None,next_cursor=None):
    if type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid page size')
    for value in (previous,next_cursor): cursor_url('/',value)
    return {'per_page':size,'previous_cursor':previous,'next_cursor':next_cursor,'has_more':next_cursor is not None}

def cursor_resource(items,size,url,serialize,*,previous=None,next_cursor=None,parameter='cursor'):
    from itertools import islice
    meta=cursor_metadata(size,previous=previous,next_cursor=next_cursor)
    rows=list(islice(items,size+1))
    if len(rows)>size: raise ValueError('Page exceeds size')
    return {'data':[serialize(x) for x in rows],'meta':meta,'links':cursor_navigation(url,previous=previous,next_cursor=next_cursor,parameter=parameter)}

def cursor_link_header(url,*,previous=None,next_cursor=None,parameter='cursor'):
    return link_header(cursor_navigation(url,previous=previous,next_cursor=next_cursor,parameter=parameter))

def page_size_query_value(values,parameter='per_page',default=20,maximum=100):
    if type(default) is not int or type(maximum) is not int or not 1<=default<=maximum<=1000: raise ValueError('Invalid page size limits')
    value=page_query_value(values,parameter,default)
    if value>maximum: raise ValueError('Page size exceeds maximum')
    return value

def compact_numbered_links(url,page,last,radius=2,*,parameter='page'):
    return [None if n is None else {'page':n,'url':page_url(url,n,parameter),'active':n==page} for n in compact_page_numbers(page,last,radius)]

def page_size_url(url,size,*,parameter='per_page',page_parameter='page'):
    if type(size) is not int or not 1<=size<=1000 or parameter==page_parameter: raise ValueError('Invalid page size')
    return page_url(without_page_query(url,page_parameter),size,parameter)

def parse_page_query(values,*,page_parameter='page',size_parameter='per_page',default_size=20,maximum=100):
    if page_parameter==size_parameter: raise ValueError('Conflicting pagination parameters')
    from itertools import islice
    pairs=tuple(islice(values,501))
    if len(pairs)>500: raise ValueError('Too many query pairs')
    page_url('/',1,page_parameter);page_url('/',1,size_parameter)
    return page_query_value(pairs,page_parameter),page_size_query_value(pairs,size_parameter,default_size,maximum)

def parse_cursor_query(values,*,cursor_parameter='cursor',size_parameter='per_page',default_size=20,maximum=100):
    if cursor_parameter==size_parameter: raise ValueError('Conflicting pagination parameters')
    from itertools import islice
    pairs=tuple(islice(values,501))
    if len(pairs)>500: raise ValueError('Too many query pairs')
    cursor_url('/',None,cursor_parameter);page_url('/',1,size_parameter)
    return cursor_query_value(pairs,cursor_parameter),page_size_query_value(pairs,size_parameter,default_size,maximum)

def page_item_count(total,page,size):
    start,end=item_bounds(total,page,size)
    return 0 if start is None else end-start+1

def page_has_more(page,total,size):
    return next_page(page,total,size) is not None

def page_has_previous(page,total,size):
    if not page_exists(page,total,size): raise ValueError('Page outside result set')
    return page>1

def page_for_offset(offset,total,size):
    if type(offset) is not int or offset<0: raise ValueError('Invalid offset')
    return page_for_item(offset+1,total,size)

def page_at_size(page,total,old_size,new_size):
    if not page_exists(page,total,old_size): raise ValueError('Page outside result set')
    page_count(total,new_size)
    return 1 if total==0 else page_for_item(page_offset(page,old_size)+1,total,new_size)

def page_link_header(url,page,total,size,*,parameter='page'):
    if not page_exists(page,total,size): raise ValueError('Page outside result set')
    return link_header(navigation_links(url,page,total,size,parameter=parameter))

def page_size_links(url,sizes,*,parameter='per_page',page_parameter='page'):
    if not isinstance(sizes,(list,tuple)) or not 1<=len(sizes)<=100 or len(set(sizes))!=len(sizes): raise ValueError('Invalid page sizes')
    return {n:page_size_url(url,n,parameter=parameter,page_parameter=page_parameter) for n in sizes}

def simple_paginated_resource(items,page,size,url,serialize,*,parameter='page'):
    if not callable(serialize): raise TypeError('Expected serializer')
    page_offset(page,size)
    rows,more=bounded_page(items,size)
    return {'data':[serialize(row) for row in rows],'meta':{'current_page':page,'per_page':size,'has_more':more},'links':simple_navigation(url,page,more,parameter)}

def trusted_page_base(url,origin,path):
    p=urlsplit(url); o=urlsplit(origin)
    if o.scheme not in ('https','http') or not o.netloc or o.path not in ('','/') or o.query or o.fragment or o.username is not None or o.password is not None: raise ValueError('Invalid origin')
    if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or p.scheme!=o.scheme or p.netloc!=o.netloc or p.path!=path or p.fragment or any(ord(c)<33 or ord(c)==127 or c=='\\' for c in url): raise ValueError('Untrusted pagination URL')
    return urlunsplit((o.scheme,o.netloc,path,'',''))

def trusted_page_pairs(url,allowed):
    pairs=parse_qsl(urlsplit(url).query,keep_blank_values=True,max_num_fields=100,strict_parsing=True)
    if len({k for k,v in pairs})!=len(pairs) or any(k not in allowed for k,v in pairs): raise ValueError('Unexpected query field')
    return tuple(pairs)

def trusted_page_query(url,origin,path,allowed):
    base=trusted_page_base(url,origin,path)
    return base,dict(trusted_page_pairs(url,allowed))

def trusted_page_link(url,origin,path,allowed,page):
    base,query=trusted_page_query(url,origin,path,(*allowed,'page'))
    query.pop('page',None)
    return page_url(base+'?'+urlencode(query),page)

def trusted_cursor_link(url,origin,path,allowed,cursor):
    base,query=trusted_page_query(url,origin,path,(*allowed,'cursor'))
    query.pop('cursor',None)
    return cursor_url(base+'?'+urlencode(query),cursor)

def trusted_page_navigation(url,origin,path,allowed,page,total,size):
    if not page_exists(page,total,size): raise ValueError('Page outside inventory')
    base=trusted_page_link(url,origin,path,allowed,page)
    return navigation_links(base,page,total,size)

def trusted_cursor_navigation(url,origin,path,allowed,*,previous=None,next_cursor=None):
    base=trusted_cursor_link(url,origin,path,allowed,None)
    return cursor_navigation(base,previous=previous,next_cursor=next_cursor)

def trusted_page_filter_key(url,origin,path,allowed):
    base,query=trusted_page_query(url,origin,path,(*allowed,'page','cursor'))
    return base,tuple(sorted((k,v) for k,v in query.items() if k not in ('page','cursor')))

def trusted_page_same_filters(first,second,origin,path,allowed):
    return trusted_page_filter_key(first,origin,path,allowed)==trusted_page_filter_key(second,origin,path,allowed)

def trusted_page_link_header(url,origin,path,allowed,page,total,size):
    return link_header(trusted_page_navigation(url,origin,path,allowed,page,total,size))
