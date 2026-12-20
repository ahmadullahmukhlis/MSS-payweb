from sqlalchemy import select
from .billing import BillingEvent
def event_inventory(db,*,after="",limit=100,kind=None):
    if type(limit) is not int or not 1<=limit<=500 or not isinstance(after,str) or len(after)>255:raise ValueError("Invalid page")
    statement=select(BillingEvent).where(BillingEvent.id>after)
    if kind is not None:statement=statement.where(BillingEvent.kind==kind)
    with db.transaction() as s:
        rows=list(s.scalars(statement.order_by(BillingEvent.id).limit(limit+1)))
        items=[{"id":row.id,"kind":row.kind,"created":row.created} for row in rows[:limit]]
    return {"items":items,"next_cursor":items[-1]["id"] if len(rows)>limit else None}

def validate_page_options(after,limit,kind):
    if not isinstance(after,str) or len(after)>255 or type(limit) is not int or not 1<=limit<=500 or (kind is not None and (not isinstance(kind,str) or not 1<=len(kind)<=255)):
        raise ValueError("Invalid inventory selection")
    return after,limit,kind

def validate_page(page,after,limit):
    items=page["items"];cursor=page["next_cursor"]
    if not isinstance(items,list) or len(items)>limit:
        raise ValueError("Invalid inventory page")
    ids=[]
    for item in items:
        if not isinstance(item["id"],str) or not item["id"] or item["id"]==after or item["id"] in ids or not isinstance(item["kind"],str):
            raise ValueError("Invalid event metadata")
        ids.append(item["id"])
    if cursor is not None and (not ids or cursor!=ids[-1] or len(ids)!=limit):
        raise ValueError("Invalid cursor")
    return page

def authorized_page(db,*,actor,authorize,after="",limit=100,kind=None):
    validate_page_options(after,limit,kind)
    if actor is None or not callable(authorize) or authorize(actor,kind) is not True:
        raise PermissionError("Inventory denied")
    return validate_page(event_inventory(db,after=after,limit=limit,kind=kind),after,limit)

def iter_event_pages(db,*,actor,authorize,after="",limit=100,kind=None,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:
        raise ValueError("Invalid page budget")
    seen={after}
    for _ in range(max_pages):
        page=authorized_page(db,actor=actor,authorize=authorize,after=after,limit=limit,kind=kind)
        cursor=page["next_cursor"]
        if cursor is not None and cursor in seen:
            raise RuntimeError("Repeated cursor")
        yield page
        if cursor is None:return
        seen.add(cursor);after=cursor

def collect_events(db,**options):
    items=[];seen=set();cursor=None
    for page in iter_event_pages(db,**options):
        for item in page["items"]:
            if item["id"] in seen:
                raise RuntimeError("Repeated event")
            seen.add(item["id"]);items.append(item)
        cursor=page["next_cursor"]
    return {"items":items,"next_cursor":cursor}

def event_kind_counts(page):
    from collections import Counter
    return dict(Counter(item["kind"] for item in page["items"]))

def event_ids(page):
    return tuple(item["id"] for item in page["items"])

def inventory_report(page):
    return {"count":len(page["items"]),"kinds":event_kind_counts(page),"complete":page["next_cursor"] is None,"next_cursor":page["next_cursor"]}

def require_complete_inventory(page):
    if page["next_cursor"] is not None:
        raise RuntimeError("Inventory traversal incomplete")
    return page

def authorized_inventory_report(db,**options):
    return inventory_report(collect_events(db,**options))
