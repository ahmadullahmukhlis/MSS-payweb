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

def sum_values(query,field):
    return aggregate(query,field,'sum')['value']

def average_value(query,field):
    return aggregate(query,field,'avg')['value']

def minimum_value(query,field):
    return aggregate(query,field,'min')['value']

def maximum_value(query,field):
    return aggregate(query,field,'max')['value']

def numeric_summary(query,field):
    query=_query(query)
    if field not in query.store.fields:raise ValueError('Unknown field')
    pipeline=[{'$match':query.predicate()},{'$match':{field:{'$type':'number'}}},{'$group':{'_id':None,'count':{'$sum':1},'sum':{'$sum':'$'+field},'avg':{'$avg':'$'+field},'min':{'$min':'$'+field},'max':{'$max':'$'+field}}}]
    rows=list(query.store.collection.aggregate(pipeline))
    return {k:rows[0][k] for k in ('count','sum','avg','min','max')} if rows else {'count':0,'sum':0,'avg':None,'min':None,'max':None}

def group_counts(query,field,*,limit=100):
    query=_query(query)
    if field not in query.store.fields or type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid grouping')
    rows=list(query.store.collection.aggregate([{'$match':query.predicate()},{'$group':{'_id':'$'+field,'count':{'$sum':1}}},{'$sort':{'count':-1,'_id':1}},{'$limit':limit+1}]))
    if len(rows)>limit:raise ValueError('Group budget exceeded')
    return [{'value':r['_id'],'count':r['count']} for r in rows]

def group_numeric(query,group,field,operation,*,limit=100):
    query=_query(query)
    if group not in query.store.fields or field not in query.store.fields or operation not in ('sum','avg','min','max') or type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid grouping')
    rows=list(query.store.collection.aggregate([{'$match':query.predicate()},{'$match':{field:{'$type':'number'}}},{'$group':{'_id':'$'+group,'value':{'$'+operation:'$'+field},'count':{'$sum':1}}},{'$sort':{'_id':1}},{'$limit':limit+1}]))
    if len(rows)>limit:raise ValueError('Group budget exceeded')
    return [{'group':r['_id'],'value':r['value'],'count':r['count']} for r in rows]

def numeric_count(query,field):
    return numeric_summary(query,field)['count']

def distinct_count(query,field,*,limit=100):
    return len(distinct(query,field,limit=limit))

def numeric_range(query,field):
    summary=numeric_summary(query,field)
    return None if not summary['count'] else (summary['min'],summary['max'])
