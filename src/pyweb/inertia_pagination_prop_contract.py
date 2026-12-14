from .inertia_extras import Scroll
def page_payload(items,*,page,per_page,total):
    if any(type(v) is not int for v in (page,per_page,total)) or page<1 or not 1<=per_page<=1000 or total<0:raise ValueError("Invalid pagination")
    if not isinstance(items,list) or len(items)>per_page or len(items)>max(0,total-(page-1)*per_page):raise ValueError("Invalid page items")
    last=max(1,(total+per_page-1)//per_page)
    if page>last:raise ValueError("Page out of range")
    return {"data":items,"current_page":page,"per_page":per_page,"total":total,"last_page":last}
