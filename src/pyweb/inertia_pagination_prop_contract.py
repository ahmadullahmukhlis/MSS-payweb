from .inertia_extras import Scroll
def page_payload(items,*,page,per_page,total):
    if any(type(v) is not int for v in (page,per_page,total)) or page<1 or not 1<=per_page<=1000 or total<0:raise ValueError("Invalid pagination")
    if not isinstance(items,list) or len(items)>per_page or len(items)>max(0,total-(page-1)*per_page):raise ValueError("Invalid page items")
    last=max(1,(total+per_page-1)//per_page)
    if page>last:raise ValueError("Page out of range")
    return {"data":items,"current_page":page,"per_page":per_page,"total":total,"last_page":last}

def validate_payload(payload):
    if not isinstance(payload,dict):raise ValueError("Invalid payload")
    row=page_payload(payload["data"],page=payload["current_page"],per_page=payload["per_page"],total=payload["total"])
    if row["last_page"]!=payload["last_page"]:raise ValueError("Inconsistent last page")
    return row

def page_offset(payload):
    row=validate_payload(payload)
    return (row["current_page"]-1)*row["per_page"]

def item_bounds(payload):
    row=validate_payload(payload);offset=page_offset(row)
    return (offset+1,offset+len(row["data"])) if row["data"] else (None,None)

def previous_page(payload):
    row=validate_payload(payload)
    return row["current_page"]-1 if row["current_page"]>1 else None

def next_page(payload):
    row=validate_payload(payload)
    return row["current_page"]+1 if row["current_page"]<row["last_page"] else None

def page_window(payload,*,radius=2):
    row=validate_payload(payload)
    if type(radius) is not int or not 0<=radius<=10:raise ValueError("Invalid radius")
    return tuple(range(max(1,row["current_page"]-radius),min(row["last_page"],row["current_page"]+radius)+1))

def navigation_payload(payload):
    row=validate_payload(payload)
    return {"previous":previous_page(row),"next":next_page(row),"window":page_window(row),"first":1,"last":row["last_page"]}

def map_items(payload,transform):
    if not callable(transform):raise TypeError("Transform required")
    row=validate_payload(payload)
    return page_payload([transform(item) for item in row["data"]],page=row["current_page"],per_page=row["per_page"],total=row["total"])

def require_full_page(payload):
    row=validate_payload(payload)
    expected=min(row["per_page"],max(0,row["total"]-page_offset(row)))
    if len(row["data"])!=expected:raise ValueError("Incomplete page")
    return row

def page_report(payload):
    row=validate_payload(payload)
    return {"page":row["current_page"],"count":len(row["data"]),"bounds":item_bounds(row),"navigation":navigation_payload(row)}
