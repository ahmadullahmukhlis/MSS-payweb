from sqlalchemy import inspect,func,select
def _col(q,name):
    if name not in inspect(q.model).column_attrs:raise ValueError("Unknown column")
    return getattr(q.model,name)
def _rows(q,*expressions):
    return [tuple(r) for r in q.session.execute(q._select().with_only_columns(*expressions))]
def project(q,*names):
    if not names or len(set(names))!=len(names):raise ValueError("Expected distinct columns")
    return [dict(zip(names,r,strict=True)) for r in _rows(q,*[_col(q,n) for n in names])]
def pairs(q,key,value):return _rows(q,_col(q,key),_col(q,value))
def keyed_values(q,key,value):
    result={}
    for k,v in pairs(q,key,value):
        if k in result:raise ValueError("Duplicate key")
        result[k]=v
    return result
def grouped_count(q,name):
    sub=q._select().order_by(None).with_only_columns(_col(q,name).label("k")).subquery()
    return list(q.session.execute(select(sub.c.k,func.count()).group_by(sub.c.k)))
def _aggregate(q,key,value,operation):
    sub=q._select().order_by(None).with_only_columns(_col(q,key).label("k"),_col(q,value).label("v")).subquery()
    return list(q.session.execute(select(sub.c.k,operation(sub.c.v)).group_by(sub.c.k)))
def grouped_sum(q,key,value):return _aggregate(q,key,value,func.sum)
def grouped_avg(q,key,value):return _aggregate(q,key,value,func.avg)
def grouped_min(q,key,value):return _aggregate(q,key,value,func.min)
def grouped_max(q,key,value):return _aggregate(q,key,value,func.max)
def distinct_count(q,name):
    sub=q._select().with_only_columns(_col(q,name).label("v")).subquery()
    return q.session.scalar(select(func.count(func.distinct(sub.c.v))))
def null_count(q,name):return q.filter(_col(q,name).is_(None)).count()
def nonnull_count(q,name):return q.filter(_col(q,name).is_not(None)).count()
def column_range(q,name):
    sub=q._select().with_only_columns(_col(q,name).label("v")).subquery()
    return tuple(q.session.execute(select(func.min(sub.c.v),func.max(sub.c.v))).one())
