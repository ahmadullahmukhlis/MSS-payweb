"""Scoped administrative resource filtering with explicit field and operator policies."""
from fastapi import HTTPException
from sqlalchemy import select
from .nova_resources import AdminResources

def filtered_page(service,user,name,filters,*,allowed,after=0,limit=20):
    if not isinstance(service,AdminResources):raise TypeError("Resource registry required")
    resource=service.resources.get(name)
    if user is None or resource is None or resource.authorize(user,"list") is not True:
        raise HTTPException(404,"Resource unavailable")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid page")
    if not isinstance(allowed,dict) or not set(allowed)<=set(resource.fields) or any(t not in (str,int,bool,type(None)) for t in allowed.values()):
        raise ValueError("Explicit typed filter catalog required")
    if not isinstance(filters,dict) or len(filters)>16 or not set(filters)<=set(allowed):
        raise ValueError("Invalid filters")
    scope=resource.scope(user)
    if scope is None or type(scope) is bool:raise HTTPException(403,"Row scope required")
    columns=[getattr(resource.model,f) for f in resource.fields]
    stmt=select(resource.pk,*columns).where(scope,resource.pk>after)
    if hasattr(resource.model,"deleted_at"):stmt=stmt.where(resource.model.deleted_at.is_(None))
    for field,value in filters.items():
        if type(value) is not allowed[field] or (isinstance(value,str) and len(value)>256) or (type(value) is int and not -(2**63)<=value<2**63):
            raise ValueError("Invalid filter value")
        if isinstance(value,str):
            try: value.encode("utf-8")
            except UnicodeEncodeError: raise ValueError("Invalid filter encoding") from None
        attr=getattr(resource.model,field)
        stmt=stmt.where(attr.is_(None) if value is None else attr==value)
    with service.db.transaction() as s:rows=s.execute(stmt.order_by(resource.pk).limit(limit+1)).all()
    return {"data":[{"id":r[0],"fields":dict(zip(resource.fields,r[1:]))} for r in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

def filter_catalog(allowed):
    if not isinstance(allowed,dict) or len(allowed)>100 or any(not isinstance(k,str) or not k or t not in (str,int,bool,type(None)) for k,t in allowed.items()):raise ValueError('Invalid filter catalog')
    return dict(allowed)

def validate_filter_values(filters,allowed):
    allowed=filter_catalog(allowed)
    if not isinstance(filters,dict) or len(filters)>16 or not filters.keys()<=allowed.keys():raise ValueError('Invalid filters')
    for field,value in filters.items():
        if type(value) is not allowed[field] or isinstance(value,str) and len(value)>256 or type(value) is int and not -2**63<=value<2**63:raise ValueError('Invalid filter value')
        if isinstance(value,str):value.encode('utf-8')
    return dict(filters)

def parse_filter_parameters(parameters,allowed):
    import re
    allowed=filter_catalog(allowed)
    if not isinstance(parameters,dict) or not parameters.keys()<=allowed.keys():raise ValueError('Invalid parameters')
    rows={}
    for name,value in parameters.items():
        if not isinstance(value,str):raise ValueError('Expected text parameter')
        kind=allowed[name]
        if kind is int:
            if not re.fullmatch(r'-?(?:0|[1-9][0-9]{0,18})',value):raise ValueError('Invalid integer')
            value=int(value)
        elif kind is bool:
            if value not in ('true','false'):raise ValueError('Invalid boolean')
            value=value=='true'
        elif kind is type(None):
            if value!='null':raise ValueError('Invalid null')
            value=None
        rows[name]=value
    return validate_filter_values(rows,allowed)

def filter_parameter_document(filters,allowed):
    rows=validate_filter_values(filters,allowed)
    return {k:('null' if v is None else 'true' if v is True else 'false' if v is False else str(v)) for k,v in rows.items()}

def merge_filters(left,right,allowed):
    a,b=map(lambda v:validate_filter_values(v,allowed),(left,right))
    if any(a[k]!=b[k] for k in a.keys()&b.keys()):raise ValueError('Conflicting filters')
    return validate_filter_values({**a,**b},allowed)

def filtered_page_parameters(service,user,name,parameters,*,allowed,after=0,limit=20):
    return filtered_page(service,user,name,parse_filter_parameters(parameters,allowed),allowed=allowed,after=after,limit=limit)

def validate_filtered_page(page):
    if not isinstance(page,dict) or set(page)!={'data','next_after'} or not isinstance(page['data'],list) or len(page['data'])>100:raise ValueError('Invalid page')
    ids=[]
    for row in page['data']:
        if not isinstance(row,dict) or set(row)!={'id','fields'} or type(row['id']) is not int or not 1<=row['id']<2**63 or not isinstance(row['fields'],dict):raise ValueError('Invalid resource row')
        ids.append(row['id'])
    if ids!=sorted(set(ids)) or page['next_after'] is not None and (not ids or type(page['next_after']) is not int or page['next_after']!=ids[-1]):raise ValueError('Invalid cursor')
    return page

def filtered_pages(service,user,name,filters,*,allowed,after=0,limit=20,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page budget')
    filters=validate_filter_values(filters,allowed)
    for _ in range(max_pages):
        page=validate_filtered_page(filtered_page(service,user,name,filters,allowed=allowed,after=after,limit=limit))
        if any(r['id']<=after for r in page['data']):raise RuntimeError('Nonadvancing cursor')
        yield page
        if page['next_after'] is None:return
        after=page['next_after']

def collect_filtered_pages(pages,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid row budget')
    rows=[];cursor=None;complete=False;count=0
    for page in islice(pages,101):
        if complete or count>=100:raise ValueError('Invalid page sequence')
        page=validate_filtered_page(page);count+=1
        if rows and any(r['id']<=rows[-1]['id'] for r in page['data']):raise ValueError('Overlapping pages')
        rows.extend(page['data']);cursor=page['next_after'];complete=cursor is None
        if len(rows)>maximum:raise ValueError('Row budget exceeded')
    return {'data':rows,'next_after':cursor,'complete':complete,'pages':count}

def filtered_resource_report(service,user,name,filters,*,allowed,maximum=1000,**options):
    result=collect_filtered_pages(filtered_pages(service,user,name,filters,allowed=allowed,**options),maximum=maximum)
    return {'count':len(result['data']),'complete':result['complete'],'next_after':result['next_after'],'pages':result['pages']}
