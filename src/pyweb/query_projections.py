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

def projection_fields(q,names):
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):raise ValueError('Invalid projection')
    return tuple(_col(q,n) for n in names)

def project_bounded(q,*names,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid projection budget')
    columns=projection_fields(q,names);stmt=q._select().with_only_columns(*columns)
    limit=stmt._limit_clause
    if limit is not None and (type(getattr(limit,'value',None)) is not int or limit.value<0):raise ValueError('Unsupported existing limit')
    stmt=stmt.limit(min(limit.value,maximum+1) if limit is not None else maximum+1)
    rows=q.session.execute(stmt).all()
    if len(rows)>maximum:raise ValueError('Projection budget exceeded')
    return [dict(zip(names,row,strict=True)) for row in rows]

def project_first(q,*names):
    return next(iter(project_bounded(q.limit(1),*names,maximum=1)),None)

def project_sole(q,*names):
    rows=project_bounded(q,*names,maximum=2)
    if len(rows)!=1:raise LookupError('Expected one projected row')
    return rows[0]

def project_index(q,key,*names,maximum=1000):
    rows=project_bounded(q,key,*names,maximum=maximum);result={}
    for row in rows:
        identity=row.pop(key)
        if identity is None or identity in result:raise ValueError('Duplicate or null key')
        result[identity]=row
    return result

def project_column_values(q,name,*,maximum=1000):
    return tuple(row[name] for row in project_bounded(q,name,maximum=maximum))

def project_unique_values(q,name,*,maximum=1000):
    return tuple(dict.fromkeys(project_column_values(q,name,maximum=maximum)))

def grouped_summary(q,key,value,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid group budget')
    sub=q._select().with_only_columns(_col(q,key).label('k'),_col(q,value).label('v')).subquery()
    stmt=select(sub.c.k,func.count(),func.count(sub.c.v),func.sum(sub.c.v),func.avg(sub.c.v),func.min(sub.c.v),func.max(sub.c.v)).group_by(sub.c.k).limit(maximum+1)
    rows=q.session.execute(stmt).all()
    if len(rows)>maximum:raise ValueError('Group budget exceeded')
    return [dict(zip(('key','count','nonnull','sum','avg','min','max'),row,strict=True)) for row in rows]

def projection_null_report(q,*names):
    cols=projection_fields(q,names);sub=q._select().with_only_columns(*(c.label(f'v{i}') for i,c in enumerate(cols))).subquery()
    row=q.session.execute(select(func.count(),*(func.count(sub.c[f'v{i}']) for i in range(len(cols))))).one()
    return {name:{'nonnull':row[i+1],'null':row[0]-row[i+1]} for i,name in enumerate(names)}

def project_map(q,names,callback,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    projection_fields(q,names)
    return tuple(sync_call(callback,row) for row in project_bounded(q,*names,maximum=maximum))
