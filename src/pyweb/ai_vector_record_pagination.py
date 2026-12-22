from sqlalchemy import select,func
from .agents import VectorRecord
def record_page(db,collection,*,authorize,actor,after="",limit=50):
    if authorize(actor,collection,"read") is not True:raise PermissionError("Collection unavailable")
    if not isinstance(collection,str) or not 1<=len(collection)<=120 or not isinstance(after,str) or len(after)>180 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid page")
    with db.transaction() as s:
        rows=list(s.execute(select(VectorRecord.key,func.length(VectorRecord.text)).where(VectorRecord.collection==collection,VectorRecord.key>after).order_by(VectorRecord.key).limit(limit+1)))
    items=[{"id":key,"characters":length} for key,length in rows[:limit]]
    return {"items":items,"next_cursor":items[-1]["id"] if len(rows)>limit else None}

def page_ids(page):
    return tuple(row["id"] for row in page["items"])

def page_characters(page):
    return sum(row["characters"] for row in page["items"])

def page_summary(page):
    return {"count":len(page["items"]),"characters":page_characters(page),"has_more":page["next_cursor"] is not None}

def validate_page(page,after=""):
    if not isinstance(page,dict) or not isinstance(page.get("items"),list) or len(page["items"])>500:raise ValueError("Invalid page")
    last=after
    for row in page["items"]:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or row["id"]<=last or type(row.get("characters")) is not int or row["characters"]<0:raise ValueError("Invalid record")
        last=row["id"]
    cursor=page.get("next_cursor")
    if cursor is not None and (not page["items"] or cursor!=last):raise ValueError("Invalid cursor")
    return page

def iter_record_pages(db,collection,*,authorize,actor,after="",limit=50,max_pages=20):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
    for _ in range(max_pages):
        result=validate_page(record_page(db,collection,authorize=authorize,actor=actor,after=after,limit=limit),after)
        yield result
        if result["next_cursor"] is None:return
        after=result["next_cursor"]

def collect_records(db,collection,**options):
    items=[];cursor=None
    for result in iter_record_pages(db,collection,**options):
        items.extend(result["items"]);cursor=result["next_cursor"]
    return {"items":items,"next_cursor":cursor}

def record_ids(db,collection,**options):
    result=collect_records(db,collection,**options)
    return {"ids":page_ids(result),"next_cursor":result["next_cursor"]}

def record_inventory_summary(db,collection,**options):
    result=collect_records(db,collection,**options)
    return {**page_summary(result),"next_cursor":result["next_cursor"]}

def largest_records(db,collection,*,top=10,**options):
    if type(top) is not int or not 1<=top<=100:raise ValueError("Invalid selection")
    result=collect_records(db,collection,**options)
    return {"items":sorted(result["items"],key=lambda row:(-row["characters"],row["id"]))[:top],"next_cursor":result["next_cursor"]}

def filter_record_lengths(db,collection,*,minimum=0,maximum=1000000,**options):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum:raise ValueError("Invalid length bounds")
    result=collect_records(db,collection,**options)
    return {"items":[row for row in result["items"] if minimum<=row["characters"]<=maximum],"next_cursor":result["next_cursor"]}

def page_first_id(page,after=''):
    return next(iter(page_ids(validate_page(page,after))),None)

def page_last_id(page,after=''):
    rows=page_ids(validate_page(page,after))
    return rows[-1] if rows else None

def page_is_complete(page):
    return validate_page(page)['next_cursor'] is None

def page_character_bounds(page):
    values=[r['characters'] for r in validate_page(page)['items']]
    return (min(values),max(values)) if values else None

def page_character_average(page):
    from fractions import Fraction
    rows=validate_page(page)['items']
    return Fraction(sum(r['characters'] for r in rows),len(rows)) if rows else None

def page_select_ids(page,identities):
    rows=validate_page(page)['items']
    if not isinstance(identities,(tuple,list)) or len(identities)>500 or any(not isinstance(v,str) for v in identities): raise ValueError('Invalid identities')
    return tuple(dict(v) for v in rows if v['id'] in identities)

def page_require_character_budget(page,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid character budget')
    page=validate_page(page)
    if page_characters(page)>maximum: raise ValueError('Character budget exceeded')
    return page

def page_merge_metadata(pages,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid page budget')
    rows=tuple(islice(pages,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError('Invalid page count')
    after='';items=[]
    for i,page in enumerate(rows):
        if i and after is None: raise ValueError('Page follows terminal cursor')
        page=validate_page(page,after);items.extend(dict(v) for v in page['items']);after=page['next_cursor']
    return {'items':items,'next_cursor':after}

def page_inventory_report(pages,**options):
    result=page_merge_metadata(pages,**options)
    return {'count':len(result['items']),'characters':page_characters(result),'complete':result['next_cursor'] is None}

def page_require_complete_inventory(pages,**options):
    result=page_merge_metadata(pages,**options)
    if result['next_cursor'] is not None: raise ValueError('Incomplete inventory')
    return result['items']

def record_checkpoint(collection,after=""):
    if not isinstance(collection,str) or not 1<=len(collection)<=120 or not isinstance(after,str) or len(after)>180:raise ValueError("Invalid checkpoint")
    return {"collection":collection,"after":after}

def record_checkpoint_document(checkpoint):
    import json
    if not isinstance(checkpoint,dict) or set(checkpoint)!={"collection","after"}:raise ValueError("Invalid checkpoint")
    return json.dumps(record_checkpoint(**checkpoint),sort_keys=True,separators=(",",":"))

def record_checkpoint_digest(checkpoint):
    import hashlib
    return hashlib.sha256(record_checkpoint_document(checkpoint).encode()).hexdigest()

def record_checkpoint_parse(raw,collection):
    import json
    if not isinstance(raw,str) or len(raw)>2048:raise ValueError("Invalid checkpoint document")
    row=json.loads(raw)
    if not isinstance(row,dict) or set(row)!={"collection","after"}:raise ValueError("Invalid checkpoint")
    row=record_checkpoint(**row)
    if row["collection"]!=collection:raise PermissionError("Checkpoint collection mismatch")
    return row

def record_checkpoint_advance(checkpoint,page):
    checkpoint=record_checkpoint(**checkpoint);page=validate_page(page,checkpoint["after"])
    return record_checkpoint(checkpoint["collection"],page["next_cursor"]) if page["next_cursor"] is not None else None

def record_checkpoint_page(db,checkpoint,*,actor,authorize,limit=50):
    checkpoint=record_checkpoint(**checkpoint)
    if actor is None or not callable(authorize):raise PermissionError("Collection unavailable")
    page=validate_page(record_page(db,checkpoint["collection"],actor=actor,authorize=authorize,after=checkpoint["after"],limit=limit),checkpoint["after"])
    return {"page":page,"checkpoint":record_checkpoint_advance(checkpoint,page)}

def record_checkpoint_iter(db,checkpoint,*,actor,authorize,limit=50,max_pages=20):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError("Invalid page budget")
    checkpoint=record_checkpoint(**checkpoint)
    for _ in range(max_pages):
        row=record_checkpoint_page(db,checkpoint,actor=actor,authorize=authorize,limit=limit)
        yield row
        checkpoint=row["checkpoint"]
        if checkpoint is None:return

def record_checkpoint_collect(db,checkpoint,*,actor,authorize,max_characters=1000000,**options):
    if type(max_characters) is not int or not 0<=max_characters<=100000000:raise ValueError("Invalid character budget")
    result=[];total=0;cursor=checkpoint
    for row in record_checkpoint_iter(db,checkpoint,actor=actor,authorize=authorize,**options):
        size=page_characters(row["page"])
        if total+size>max_characters:break
        result.extend(row["page"]["items"]);total+=size;cursor=row["checkpoint"]
    return {"items":result,"characters":total,"checkpoint":cursor}

def record_checkpoint_require_complete(result):
    if result.get("checkpoint") is not None:raise ValueError("Inventory incomplete")
    return result["items"]

def record_checkpoint_summary(result):
    return {"count":len(result["items"]),"characters":result["characters"],"complete":result["checkpoint"] is None}
