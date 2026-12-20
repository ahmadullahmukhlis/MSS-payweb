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
