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

def event_metadata_index(page):
    items=page['items']
    if not isinstance(items,list) or len(items)>50000: raise ValueError('Invalid inventory')
    result={}
    for v in items:
        if not isinstance(v,dict) or not isinstance(v.get('id'),str) or not v['id'] or v['id'] in result or not isinstance(v.get('kind'),str) or not v['kind']: raise ValueError('Invalid event metadata')
        result[v['id']]={'id':v['id'],'kind':v['kind'],'created':v['created']}
    return result

def event_kind_names(page):
    return tuple(sorted({v['kind'] for v in event_metadata_index(page).values()}))

def event_select_kind(page,kind):
    if not isinstance(kind,str) or not kind: raise ValueError('Invalid kind')
    return tuple(v for v in event_metadata_index(page).values() if v['kind']==kind)

def event_missing_ids(page,required):
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(v,str) or not v for v in required): raise ValueError('Invalid identities')
    actual=event_metadata_index(page)
    return tuple(v for v in dict.fromkeys(required) if v not in actual)

def event_require_ids(page,required):
    require_complete_inventory(page)
    if event_missing_ids(page,required): raise ValueError('Required event missing')
    return page

def event_kind_budget(page,limits):
    if not isinstance(limits,dict) or any(not isinstance(k,str) or type(v) is not int or v<0 for k,v in limits.items()): raise ValueError('Invalid event budget')
    require_complete_inventory(page);event_metadata_index(page);actual=event_kind_counts(page)
    if any(v>limits.get(k,0) for k,v in actual.items()): raise ValueError('Event budget exceeded')
    return actual

def event_metadata_changes(previous,current):
    require_complete_inventory(previous);require_complete_inventory(current);a,b=map(event_metadata_index,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def event_require_append_only(previous,current):
    row=event_metadata_changes(previous,current)
    if row['removed'] or row['changed']: raise ValueError('Event history changed')
    return row

def event_inventory_digest(page):
    import hashlib,json
    require_complete_inventory(page);rows=event_metadata_index(page)
    return hashlib.sha256(json.dumps([rows[k] for k in sorted(rows)],sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()

def event_inventory_audit(page):
    require_complete_inventory(page);event_metadata_index(page)
    return {**inventory_report(page),'digest':event_inventory_digest(page)}
