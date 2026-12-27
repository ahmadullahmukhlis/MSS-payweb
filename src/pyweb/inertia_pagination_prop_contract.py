from .inertia_extras import Scroll
def page_payload(items,*,page,per_page,total):
    if any(type(v) is not int for v in (page,per_page,total)) or page<1 or not 1<=per_page<=1000 or total<0:raise ValueError("Invalid pagination")
    if not isinstance(items,list) or len(items)>per_page or len(items)>max(0,total-(page-1)*per_page):raise ValueError("Invalid page items")
    last=max(1,(total+per_page-1)//per_page)
    if page>last:raise ValueError("Page out of range")
    return {"data":list(items),"current_page":page,"per_page":per_page,"total":total,"last_page":last}

def validate_payload(payload):
    if not isinstance(payload,dict) or not {"data","current_page","per_page","total","last_page"}<=payload.keys() or type(payload["last_page"]) is not int:raise ValueError("Invalid payload")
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
    from .orm_tools import sync_call
    return page_payload([sync_call(transform,item) for item in row["data"]],page=row["current_page"],per_page=row["per_page"],total=row["total"])

def require_full_page(payload):
    row=validate_payload(payload)
    expected=min(row["per_page"],max(0,row["total"]-page_offset(row)))
    if len(row["data"])!=expected:raise ValueError("Incomplete page")
    return row

def page_report(payload):
    row=validate_payload(payload)
    return {"page":row["current_page"],"count":len(row["data"]),"bounds":item_bounds(row),"navigation":navigation_payload(row)}


def complete_page(payload):
    try: require_full_page(payload)
    except (ValueError,KeyError,TypeError): return False
    return True


def page_from_sequence(items,*,page=1,per_page=15,maximum=10000):
    if not isinstance(items,(tuple,list)) or type(maximum) is not int or not 1<=maximum<=100000 or len(items)>maximum or type(page) is not int or page<1 or type(per_page) is not int or not 1<=per_page<=1000: raise ValueError('Invalid pagination')
    start=(page-1)*per_page
    return page_payload(list(items[start:start+per_page]),page=page,per_page=per_page,total=len(items))


def page_url(url,page,*,parameter='page'):
    from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
    from .inertia import local_url
    url=local_url(url)
    if type(page) is not int or page<1 or not isinstance(parameter,str) or not parameter.isidentifier() or len(parameter)>100: raise ValueError('Invalid page link')
    p=urlsplit(url);pairs=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True,max_num_fields=1000) if k!=parameter]
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode([*pairs,(parameter,page)]),p.fragment))


def page_links(payload,url,*,parameter='page',radius=2):
    row=validate_payload(payload)
    return tuple({'page':p,'url':page_url(url,p,parameter=parameter),'active':p==row['current_page']} for p in page_window(row,radius=radius))


def page_with_links(payload,url,*,parameter='page'):
    row=validate_payload(payload);prior=previous_page(row);following=next_page(row)
    return {**row,'links':page_links(row,url,parameter=parameter),'prev_page_url':page_url(url,prior,parameter=parameter) if prior else None,'next_page_url':page_url(url,following,parameter=parameter) if following else None}


def page_identity(payload,key):
    row=validate_payload(payload)
    if not isinstance(key,str) or not key: raise ValueError('Invalid identity field')
    ids=[]
    for item in row['data']:
        if not isinstance(item,dict) or type(item.get(key)) not in (int,str) or item[key]=='': raise ValueError('Invalid item identity')
        ids.append(item[key])
    if len(set(ids))!=len(ids): raise ValueError('Duplicate identity')
    return tuple(ids)


def page_slice_fields(payload,fields):
    from .inertia_page_prop_projection import checked_projection
    if not isinstance(fields,(list,tuple)): raise ValueError('Expected fields')
    return map_items(payload,lambda item:checked_projection(item,fields))


def page_summary(payload):
    row=validate_payload(payload);first,last=item_bounds(row)
    return {'from':first,'to':last,'total':row['total'],'has_more':next_page(row) is not None,'is_first':previous_page(row) is None}


def page_merge_adjacent(previous,current,*,key=None):
    a,b=map(require_full_page,(previous,current))
    if a['per_page']!=b['per_page'] or a['total']!=b['total'] or b['current_page']!=a['current_page']+1: raise ValueError('Nonadjacent pages')
    if key is not None and set(page_identity(a,key))&set(page_identity(b,key)): raise ValueError('Overlapping identities')
    return [*a['data'],*b['data']]


def page_json(payload,*,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid page budget')
    raw=json.dumps(validate_payload(payload),allow_nan=False,ensure_ascii=False,separators=(',',':'))
    if len(raw.encode())>max_bytes: raise ValueError('Page exceeds budget')
    return raw

def page_item_count(payload):
    return len(validate_payload(payload)['data'])

def page_expected_count(payload):
    row=validate_payload(payload)
    return min(row['per_page'],max(0,row['total']-page_offset(row)))

def page_missing_count(payload):
    return page_expected_count(payload)-page_item_count(payload)

def page_remaining_items(payload):
    row=validate_payload(payload)
    return max(0,row['total']-page_offset(row)-len(row['data']))

def page_is_last(payload):
    return next_page(payload) is None

def page_is_empty(payload):
    return not validate_payload(payload)['data']

def page_first_item(payload,default=None):
    return next(iter(validate_payload(payload)['data']),default)

def page_last_item(payload,default=None):
    items=validate_payload(payload)['data']
    return items[-1] if items else default

def page_identity_report(payload,key):
    ids=page_identity(payload,key)
    return {'count':len(ids),'first':ids[0] if ids else None,'last':ids[-1] if ids else None}

def page_merge_sequence(pages,*,key=None):
    if not isinstance(pages,(tuple,list)) or not 1<=len(pages)<=100: raise ValueError('Invalid pages')
    rows=[require_full_page(v) for v in pages];result=[];seen=set()
    for i,row in enumerate(rows):
        if i: page_merge_adjacent(rows[i-1],row,key=key)
        if key is not None:
            ids=set(page_identity(row,key))
            if seen&ids: raise ValueError('Overlapping identities')
            seen.update(ids)
        result.extend(row['data'])
    return result

def page_sequence_report(pages,*,key=None):
    rows=page_merge_sequence(pages,key=key);first=validate_payload(pages[0]);last=validate_payload(pages[-1])
    return {'items':rows,'first_page':first['current_page'],'last_page':last['current_page'],'total':first['total'],'complete':first['current_page']==1 and last['current_page']==last['last_page']}

def page_sequence_require_complete(pages,*,key=None):
    r=page_sequence_report(pages,key=key)
    if not r['complete']:raise ValueError('Page sequence incomplete')
    return r['items']

def page_sequence_checkpoint(pages,*,key):
    import hashlib,json
    r=page_sequence_report(pages,key=key);ids=tuple(v[key] for v in r['items'])
    return {'first_page':r['first_page'],'last_page':r['last_page'],'total':r['total'],'identities':ids,'digest':hashlib.sha256(json.dumps(r['items'],sort_keys=True,allow_nan=False).encode()).hexdigest()}

def page_sequence_verify(pages,checkpoint,*,key):
    row=page_sequence_checkpoint(pages,key=key)
    if not isinstance(checkpoint,dict) or checkpoint!=row:raise ValueError('Page snapshot changed')
    return row

def page_sequence_continue(previous,current,*,key):
    page_sequence_report(previous,key=key);page_merge_adjacent(previous[-1],current,key=key)
    return page_sequence_report([*previous,current],key=key)

def page_sequence_changes(previous,current,*,key):
    a,b=({v[key]:v for v in page_sequence_report(rows,key=key)['items']} for rows in (previous,current))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k])}

def page_authorized_projection(payload,fields,*,actor,authorize):
    from .orm_tools import sync_call
    from .inertia_page_prop_projection import checked_projection
    row=validate_payload(payload)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v) is not True for v in row['data']):raise PermissionError('Page denied')
    return map_items(row,lambda v:checked_projection(v,fields))

def page_sequence_project(pages,fields,*,key=None):
    page_sequence_report(pages,key=key)
    return tuple(page_slice_fields(v,fields) for v in pages)

def page_sequence_fetch(fetch,*,start=1,maximum=100,key=None):
    from .orm_tools import sync_call
    if not callable(fetch) or type(start) is not int or start<1 or type(maximum) is not int or not 1<=maximum<=100:raise ValueError('Invalid fetch policy')
    rows=[]
    for i in range(start,start+maximum):
        row=require_full_page(sync_call(fetch,i))
        if row['current_page']!=i:raise ValueError('Wrong page')
        if rows:page_merge_adjacent(rows[-1],row,key=key)
        rows.append(row)
        if next_page(row) is None:break
    return page_sequence_report(rows,key=key)

def page_sequence_require_total(pages,expected,*,key=None):
    r=page_sequence_report(pages,key=key)
    if type(expected) is not int or expected<0 or r['total']!=expected:raise ValueError('Total changed')
    return r
