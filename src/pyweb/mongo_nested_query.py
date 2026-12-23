"""Bounded nested equality queries using server-configured paths, not raw BSON."""
import re,json
from .mongo_nested import NestedDocuments
from .mongo_store import _key

def query_nested(store,filters,*,allowed,after=None,limit=20):
    if not isinstance(store,NestedDocuments):raise TypeError("NestedDocuments required")
    if not isinstance(allowed,dict) or not 1<=len(allowed)<=32:
        raise ValueError("Explicit nested path catalog required")
    for path,kind in allowed.items():
        if not isinstance(path,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}(?:\.[A-Za-z][A-Za-z0-9_]{0,79}){0,7}",path) or kind not in (str,int,bool):
            raise ValueError("Invalid nested path or type")
    if not isinstance(filters,dict) or len(filters)>16 or not set(filters)<=set(allowed):
        raise ValueError("Invalid filters")
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page size")
    predicate={"tenant":store.tenant}
    if after is not None:predicate["_id"]={"$gt":store.tenant+":"+_key(after)}
    for path,value in filters.items():
        if type(value) is not allowed[path] or (isinstance(value,str) and len(value.encode())>1024) or (type(value) is int and not -2**63<=value<2**63):
            raise ValueError("Invalid filter value")
        predicate["document."+path]={"$eq":value}
    rows=list(store.collection.find(predicate,{"_id":1,"version":1,"document":1}).sort("_id",1).limit(limit+1))
    data=[]
    for row in rows[:limit]:
        identity=row["_id"]
        if not isinstance(identity,str) or not identity.startswith(store.tenant+":"):
            raise ValueError("Invalid stored identity")
        version=row.get("version")
        if type(version) is not int or not 0<=version<2**53:
            raise ValueError("Invalid stored version")
        data.append({"id":_key(identity.split(":",1)[1]),"version":version,"document":store._data(row["document"])})
    return {"data":data,"next_after":data[-1]["id"] if len(rows)>limit else None}

def nested_path_catalog(allowed):
    if not isinstance(allowed,dict) or not 1<=len(allowed)<=32:raise ValueError('Invalid path catalog')
    for path,kind in allowed.items():
        if not isinstance(path,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,79}(?:\.[A-Za-z][A-Za-z0-9_]{0,79}){0,7}',path) or kind not in (str,int,bool):raise ValueError('Invalid path catalog')
    return dict(allowed)

def nested_filter_value(allowed,path,value):
    catalog=nested_path_catalog(allowed)
    if path not in catalog or type(value) is not catalog[path] or isinstance(value,str) and len(value.encode())>1024 or type(value) is int and not -2**63<=value<2**63:raise ValueError('Invalid filter value')
    return value

def nested_filter_document(filters,*,allowed):
    catalog=nested_path_catalog(allowed)
    if not isinstance(filters,dict) or len(filters)>16:raise ValueError('Invalid filters')
    return {path:nested_filter_value(catalog,path,value) for path,value in filters.items()}

def nested_filter_merge(left,right,*,allowed):
    a,b=nested_filter_document(left,allowed=allowed),nested_filter_document(right,allowed=allowed)
    if any(a[k]!=b[k] for k in a.keys()&b.keys()):raise ValueError('Conflicting filters')
    return nested_filter_document({**a,**b},allowed=allowed)

def nested_filter_select(filters,paths,*,allowed):
    rows=nested_filter_document(filters,allowed=allowed)
    if not isinstance(paths,(tuple,list)) or len(set(paths))!=len(paths) or not set(paths)<=rows.keys():raise ValueError('Invalid selection')
    return {path:rows[path] for path in paths}

def nested_filter_predicate(filters,*,allowed):
    return {'document.'+path:{'$eq':value} for path,value in nested_filter_document(filters,allowed=allowed).items()}

def nested_pages(store,filters,*,allowed,after=None,limit=20,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100:raise ValueError('Invalid page budget')
    filters=nested_filter_document(filters,allowed=allowed)
    for _ in range(max_pages):
        page=query_nested(store,filters,allowed=allowed,after=after,limit=limit)
        yield page
        cursor=page['next_after']
        if cursor is None:return
        if cursor==after:raise RuntimeError('Nonadvancing cursor')
        after=cursor

def nested_collect(store,filters,*,allowed,after=None,limit=20,max_pages=10):
    return [row for page in nested_pages(store,filters,allowed=allowed,after=after,limit=limit,max_pages=max_pages) for row in page['data']]

def nested_first(store,filters,*,allowed):
    data=query_nested(store,filters,allowed=allowed,limit=1)['data']
    return data[0] if data else None

def nested_exists(store,filters,*,allowed):
    return nested_first(store,filters,allowed=allowed) is not None
