"""Bounded aggregates over the existing immutable tenant query."""
from .mongo_query import Query
def _query(query):
    if not isinstance(query,Query):raise TypeError("Query required")
    return query
def count(query):
    query=_query(query)
    return query.store.collection.count_documents(query.predicate())
def aggregate(query,field,operation):
    query=_query(query)
    if field not in query.store.fields or operation not in ("sum","avg","min","max"):raise ValueError("Invalid aggregate")
    pipeline=[{"$match":query.predicate()},
        {"$match":{field:{"$type":"number"}}},
        {"$group":{"_id":None,"value":{"$"+operation:"$"+field},"count":{"$sum":1}}}]
    rows=list(query.store.collection.aggregate(pipeline))
    return {"count":rows[0]["count"],"value":rows[0]["value"]} if rows else {"count":0,"value":0 if operation=="sum" else None}
def distinct(query,field,*,limit=100):
    query=_query(query)
    if field not in query.store.fields or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid distinct options")
    rows=list(query.store.collection.aggregate([{"$match":query.predicate()},{"$group":{"_id":"$"+field}},{"$limit":limit+1}]))
    if len(rows)>limit:raise ValueError("Distinct result exceeds limit")
    return [r["_id"] for r in rows]
