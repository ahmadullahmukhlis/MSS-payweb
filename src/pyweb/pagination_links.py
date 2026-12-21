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
