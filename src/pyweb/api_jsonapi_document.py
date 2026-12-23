import json,re
from itertools import islice
from starlette.responses import Response

def resource_type(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}',value):raise ValueError('Invalid resource type')
    return value

def resource_identifier(kind,identity):
    if not isinstance(identity,str) or not 1<=len(identity)<=200 or any(ord(c)<32 or ord(c)==127 for c in identity):raise ValueError('Invalid resource ID')
    return {'type':resource_type(kind),'id':identity}

def resource_attributes(values,allowed):
    if not isinstance(values,dict) or len(values)>100 or any(not isinstance(k,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}',k) or k in ('id','type','relationships','links') or k not in allowed for k in values):raise ValueError('Invalid resource attributes')
    raw=json.dumps(values,allow_nan=False,separators=(',',':'))
    if len(raw.encode())>1048576:raise ValueError('Attribute budget exceeded')
    return json.loads(raw)

def resource_relationship(data):
    if data is None:return {'data':None}
    if isinstance(data,dict):return {'data':resource_identifier(data['type'],data['id'])}
    if not isinstance(data,(tuple,list)) or len(data)>1000:raise ValueError('Invalid linkage')
    rows=[resource_identifier(v['type'],v['id']) for v in data]
    if len({(r['type'],r['id']) for r in rows})!=len(rows):raise ValueError('Duplicate linkage')
    return {'data':rows}

def resource_links(links):
    from urllib.parse import urlsplit
    if not isinstance(links,dict) or len(links)>32:raise ValueError('Invalid links')
    for name,value in links.items():
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}',name) or not isinstance(value,str) or not value.startswith('/') or value.startswith('//') or '\\' in value or any(ord(c)<=32 or ord(c)==127 for c in value) or urlsplit(value).netloc:raise ValueError('Invalid local link')
    return dict(links)

def resource_object(kind,identity,attributes,*,allowed,relationships=None,links=None):
    row={**resource_identifier(kind,identity),'attributes':resource_attributes(attributes,allowed)}
    if relationships is not None:
        if not isinstance(relationships,dict) or len(relationships)>100 or any(not isinstance(k,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}',k) or k in ('id','type') or k in row['attributes'] for k in relationships):raise ValueError('Invalid relationships')
        row['relationships']={k:resource_relationship(v) for k,v in relationships.items()}
    if links is not None:row['links']=resource_links(links)
    return row

def resource_index(resources,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid resource budget')
    rows=tuple(islice(resources,maximum+1));result={}
    if len(rows)>maximum:raise ValueError('Resource budget exceeded')
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Invalid resource')
        key=tuple(resource_identifier(row['type'],row['id']).values())
        if key in result:raise ValueError('Duplicate resource')
        result[key]=row
    return result

def resource_document(data,*,included=(),links=None,meta=None,maximum=1000):
    primary=[] if data is None else [data] if isinstance(data,dict) else list(islice(data,maximum+1))
    a=resource_index(primary,maximum=maximum);b=resource_index(included,maximum=maximum)
    if a.keys()&b.keys():raise ValueError('Primary and included resources overlap')
    reachable=set(a);pending=list(a.values())
    while pending:
        row=pending.pop()
        for relationship in row.get('relationships',{}).values():
            linked=relationship['data'];linked=[] if linked is None else [linked] if isinstance(linked,dict) else linked
            for item in linked:
                key=(item['type'],item['id'])
                if key in b and key not in reachable:reachable.add(key);pending.append(b[key])
    if not b.keys()<=reachable:raise ValueError('Included resources require full linkage')
    result={'data':None if data is None else primary[0] if isinstance(data,dict) else primary,'jsonapi':{'version':'1.1'}}
    if b:result['included']=list(b.values())
    if links is not None:result['links']=resource_links(links)
    if meta is not None:
        if not isinstance(meta,dict):raise ValueError('Invalid metadata')
        result['meta']=meta
    return result

def resource_error_document(errors,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError('Invalid error budget')
    rows=[]
    for error in islice(errors,maximum+1):
        if len(rows)>=maximum or not isinstance(error,dict) or not {'status','title'}<=error.keys() or not error.keys()<={'status','title','code','detail','source'} or not isinstance(error['status'],str) or not re.fullmatch(r'[45][0-9]{2}',error['status']) or not isinstance(error['title'],str):raise ValueError('Invalid JSON:API error')
        rows.append(dict(error))
    if not rows:raise ValueError('Errors required')
    return {'errors':rows,'jsonapi':{'version':'1.1'}}

def jsonapi_response(document,*,status=200,max_bytes=1048576):
    if not isinstance(document,dict) or ('data' in document)==('errors' in document) or type(status) is not int or status not in (200,201,202,400,401,403,404,409,422,500) or ('errors' in document)!=(status>=400) or type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError('Invalid JSON:API response')
    raw=json.dumps(document,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    if len(raw)>max_bytes:raise ValueError('Document budget exceeded')
    return Response(raw,status_code=status,media_type='application/vnd.api+json',headers={'Cache-Control':'no-store'})
