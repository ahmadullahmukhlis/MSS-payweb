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
