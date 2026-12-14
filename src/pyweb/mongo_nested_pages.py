"""Paginate the existing nested document layout without exposing foreign rows."""
from .mongo_nested import NestedDocuments
from .mongo_store import _key

def nested_page(store,*,after=None,limit=20):
    if not isinstance(store,NestedDocuments):raise TypeError("NestedDocuments required")
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page limit")
    query={"tenant":store.tenant}
    if after is not None:query["_id"]={"$gt":store.tenant+":"+_key(after)}
    rows=list(store.collection.find(query,{"_id":1,"version":1,"document":1}).sort("_id",1).limit(limit+1))
    result=[]
    for row in rows[:limit]:
        identity=row["_id"]
        if not isinstance(identity,str) or not identity.startswith(store.tenant+":"):
            raise ValueError("Invalid stored identity")
        suffix=_key(identity.split(":",1)[1])
        version=row["version"]
        if type(version) is not int or not 0<=version<2**53:raise ValueError("Invalid stored version")
        result.append({"id":suffix,"version":version,"document":store._data(row["document"])})
    return {"data":result,"next_after":result[-1]["id"] if len(rows)>limit else None}
