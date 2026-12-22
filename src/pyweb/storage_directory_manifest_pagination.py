def inventory_page(storage,directory=None,*,after=None,limit=100,recursive=True,prefix=None):
    if type(limit) is not int or not 1<=limit<=1000 or type(recursive) is not bool:raise ValueError("Invalid page policy")
    for value in (after,prefix):
        if value is not None and (not isinstance(value,str) or len(value)>4096 or any(ord(c)<32 or ord(c)==127 for c in value)):raise ValueError("Invalid inventory filter")
    names=storage.files(directory) if recursive else storage.files(directory,recursive=False)
    selected=[name for name in sorted(names) if (after is None or name>after) and (prefix is None or name.startswith(prefix))][:limit+1]
    entries=[{**storage.metadata(name),"name":name} for name in selected[:limit]]
    return {"entries":entries,"next_cursor":selected[limit-1] if len(selected)>limit else None}

def inventory_names(storage,directory=None,*,maximum=10000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid inventory budget")
    names=list(islice(storage.files(directory),maximum+1))
    if len(names)>maximum or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError("Invalid inventory")
    return tuple(sorted(names))

def filtered_names(storage,directory=None,*,prefix="",suffix="",maximum=10000):
    if not isinstance(prefix,str) or not isinstance(suffix,str):raise ValueError("Invalid filters")
    return tuple(n for n in inventory_names(storage,directory,maximum=maximum) if n.startswith(prefix) and n.endswith(suffix))

def inventory_count(storage,directory=None,**filters):
    return len(filtered_names(storage,directory,**filters))

def inventory_exists(storage,name,directory=None,**filters):
    return name in filtered_names(storage,directory,**filters)

def inventory_metadata(storage,names,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid metadata budget")
    names=list(islice(names,maximum+1))
    if len(names)>maximum or len(set(names))!=len(names):raise ValueError("Invalid selection")
    return tuple({**storage.metadata(name),"name":name} for name in names)

def filtered_page(storage,directory=None,*,after=None,limit=100,**filters):
    if type(limit) is not int or not 1<=limit<=1000 or (after is not None and not isinstance(after,str)):raise ValueError("Invalid page")
    selected=[n for n in filtered_names(storage,directory,**filters) if after is None or n>after][:limit+1]
    return {"entries":list(inventory_metadata(storage,selected[:limit])),"next_cursor":selected[limit-1] if len(selected)>limit else None}

def inventory_size(storage,directory=None,**filters):
    total=0
    for name in filtered_names(storage,directory,**filters):
        size=storage.metadata(name)["size"]
        if type(size) is not int or size<0:raise ValueError("Invalid file size")
        total+=size
    return total

def extension_counts(storage,directory=None,**filters):
    from pathlib import PurePosixPath
    from collections import Counter
    return dict(Counter(PurePosixPath(n).suffix.lower() for n in filtered_names(storage,directory,**filters)))

def largest_files(storage,directory=None,*,limit=10,**filters):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    import heapq
    entries=({**storage.metadata(n),"name":n} for n in filtered_names(storage,directory,**filters))
    return tuple(heapq.nsmallest(limit,entries,key=lambda x:(-x["size"],x["name"])))

def inventory_summary(storage,directory=None,**filters):
    names=filtered_names(storage,directory,**filters)
    from collections import Counter
    from pathlib import PurePosixPath
    total=0
    for name in names:
        size=storage.metadata(name)["size"]
        if type(size) is not int or size<0:raise ValueError("Invalid file size")
        total+=size
    return {"count":len(names),"bytes":total,"extensions":dict(Counter(PurePosixPath(n).suffix.lower() for n in names))}


def inventory_cursor_names(names,*,after=None,limit=100):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=1000 or after is not None and not isinstance(after,str):raise ValueError('Invalid cursor')
    rows=tuple(islice(names,100001))
    if len(rows)>100000 or any(not isinstance(v,str) or not v for v in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid names')
    selected=tuple(v for v in sorted(rows) if after is None or v>after)[:limit+1]
    return {'names':selected[:limit],'next_cursor':selected[limit-1] if len(selected)>limit else None}


def inventory_cursor_pages(names,*,limit=100):
    from itertools import islice
    rows=tuple(islice(names,100001));cursor=None
    while True:
        page=inventory_cursor_names(rows,after=cursor,limit=limit)
        if not page['names']:return
        yield page
        cursor=page['next_cursor']
        if cursor is None:return


def inventory_page_checked(storage,directory=None,*,after=None,limit=100,maximum=10000):
    page=inventory_cursor_names(inventory_names(storage,directory,maximum=maximum),after=after,limit=limit)
    return {'entries':list(inventory_metadata(storage,page['names'])),'next_cursor':page['next_cursor']}


def inventory_page_authorized(storage,directory=None,*,actor,authorize,after=None,limit=100,maximum=10000):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError('Inventory denied')
    rows=inventory_names(storage,directory,maximum=maximum);page=inventory_cursor_names((k for k in rows if sync_call(authorize,actor,k) is True),after=after,limit=limit)
    return {'entries':list(inventory_metadata(storage,page['names'])),'next_cursor':page['next_cursor']}


def inventory_page_sizes(page):
    if not isinstance(page,dict) or not isinstance(page.get('entries'),list) or len(page['entries'])>1000 or any(type(v.get('size')) is not int or v['size']<0 for v in page['entries']):raise ValueError('Invalid page')
    return {'count':len(page['entries']),'bytes':sum(v['size'] for v in page['entries']),'has_more':page.get('next_cursor') is not None}


def inventory_name_changes(before,after):
    a,b=(set(inventory_names(v)) for v in (before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def inventory_size_filter(storage,directory=None,*,minimum=0,maximum_size=2**63-1,maximum=10000):
    if type(minimum) is not int or type(maximum_size) is not int or not 0<=minimum<=maximum_size:raise ValueError('Invalid size filter')
    result=[]
    for k in inventory_names(storage,directory,maximum=maximum):
        row=storage.metadata(k);size=row['size']
        if type(size) is not int or size<0:raise ValueError('Invalid size')
        if minimum<=size<=maximum_size:result.append(k)
    return tuple(result)


def inventory_group_extensions(storage,directory=None,*,maximum=10000):
    from pathlib import PurePosixPath
    result={}
    for k in inventory_names(storage,directory,maximum=maximum):result.setdefault(PurePosixPath(k).suffix.lower(),[]).append(k)
    return {k:tuple(v) for k,v in result.items()}


def inventory_page_json(storage,directory=None,**options):
    import json
    return json.dumps(inventory_page_checked(storage,directory,**options),allow_nan=False,sort_keys=True)


def inventory_page_response(storage,directory=None,**options):
    from starlette.responses import JSONResponse
    return JSONResponse(inventory_page_authorized(storage,directory,**options),headers={'Cache-Control':'no-store'})

def directory_snapshot(storage,directory=None,*,maximum=10000,max_bytes=1073741824):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError('Invalid byte budget')
    names=inventory_names(storage,directory,maximum=maximum);rows={};total=0
    for k in names:
        size=storage.metadata(k)['size']
        if type(size) is not int or size<0:raise ValueError('Invalid size')
        total+=size
        if total>max_bytes:raise ValueError('Inventory exceeds budget')
        rows[k]=size
    return rows

def directory_snapshot_validate(snapshot):
    if not isinstance(snapshot,dict) or len(snapshot)>100000 or any(not isinstance(k,str) or not k or len(k)>4096 or type(v) is not int or v<0 for k,v in snapshot.items()):raise ValueError('Invalid snapshot')
    return dict(sorted(snapshot.items()))

def directory_snapshot_digest(snapshot):
    import json,hashlib
    return hashlib.sha256(json.dumps(directory_snapshot_validate(snapshot),sort_keys=True).encode()).hexdigest()

def directory_snapshot_page(snapshot,*,after=None,limit=100):
    rows=directory_snapshot_validate(snapshot);page=inventory_cursor_names(rows,after=after,limit=limit)
    return {'entries':tuple({'name':k,'size':rows[k]} for k in page['names']),'next_cursor':page['next_cursor'],'digest':directory_snapshot_digest(rows)}

def directory_snapshot_page_verified(snapshot,digest,**options):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(directory_snapshot_digest(snapshot),digest):raise ValueError('Snapshot changed')
    return directory_snapshot_page(snapshot,**options)

def directory_snapshot_report(snapshot):
    rows=directory_snapshot_validate(snapshot)
    return {'count':len(rows),'bytes':sum(rows.values()),'digest':directory_snapshot_digest(rows)}

def directory_snapshot_changes(before,after):
    a,b=map(directory_snapshot_validate,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'resized':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])),'byte_delta':sum(b.values())-sum(a.values())}

def directory_snapshot_require_current(storage,snapshot,directory=None,**limits):
    actual=directory_snapshot(storage,directory,**limits)
    if actual!=directory_snapshot_validate(snapshot):raise ValueError('Directory changed')
    return actual

def directory_snapshot_authorized(storage,directory=None,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError('Inventory denied')
    rows=directory_snapshot(storage,directory,**limits)
    return {k:v for k,v in rows.items() if sync_call(authorize,actor,k) is True}

def directory_snapshot_select(snapshot,*,prefix='',suffix='',minimum=0,maximum_size=2**63-1):
    if not isinstance(prefix,str) or not isinstance(suffix,str) or type(minimum) is not int or type(maximum_size) is not int or not 0<=minimum<=maximum_size:raise ValueError('Invalid selection')
    return {k:v for k,v in directory_snapshot_validate(snapshot).items() if k.startswith(prefix) and k.endswith(suffix) and minimum<=v<=maximum_size}
