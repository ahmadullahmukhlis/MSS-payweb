"""Read only explicitly selected fields from an existing tenant-scoped query."""
from .mongo_query import Query
def projected_page(query,fields,*,after=None,limit=20):
    if not isinstance(query,Query):raise TypeError("Query required")
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=32 or any(not isinstance(f,str) or f not in query.store.fields for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid projection")
    if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page size")
    projection={"_id":1,"version":1,**{f:1 for f in fields}}
    rows=list(query.store.collection.find(query.predicate(after),projection).sort("_id",1).limit(limit+1))
    result=[]
    for row in rows[:limit]:
        item=query.store._public(row)
        result.append({"id":item["id"],"version":item["version"],**{f:item[f] for f in fields if f in item}})
    return {"data":result,"next_after":result[-1]["id"] if len(rows)>limit else None}
