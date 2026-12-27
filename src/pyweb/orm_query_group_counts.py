from sqlalchemy import select,func

def group_counts(statement, fields, *, minimum_count=1):
    from itertools import islice
    if isinstance(fields,(str,bytes)) or type(minimum_count) is not int or minimum_count<1:raise ValueError('Invalid grouping policy')
    fields=tuple(islice(fields,21))
    source=statement.subquery()
    if not fields or len(fields)>20 or len(set(fields))!=len(fields) or any(f not in source.c or f=="row_count" for f in fields):
        raise ValueError("Invalid grouping fields")
    cols=[source.c[f] for f in fields]
    return select(*cols,func.count().label("row_count")).group_by(*cols).having(func.count()>=minimum_count)

def group_count_rows(session,statement,fields,*,minimum_count=1,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid budget")
    result=session.execute(group_counts(statement,fields,minimum_count=minimum_count).limit(maximum+1)).mappings()
    try:
        rows=result.all()
        if len(rows)>maximum: raise ValueError("Group limit exceeded")
        return tuple(dict(r) for r in rows)
    finally: result.close()

def group_count_total(session,statement,fields,*,minimum_count=1):
    return session.scalar(select(func.count()).select_from(group_counts(statement,fields,minimum_count=minimum_count).subquery()))

def group_count_sum(session,statement,fields,*,minimum_count=1):
    sub=group_counts(statement,fields,minimum_count=minimum_count).subquery()
    return session.scalar(select(func.coalesce(func.sum(sub.c.row_count),0)))

def group_count_ordered(statement,fields,*,descending=True,minimum_count=1):
    if type(descending) is not bool: raise ValueError("Invalid direction")
    sub=group_counts(statement,fields,minimum_count=minimum_count).subquery()
    return select(sub).order_by(sub.c.row_count.desc() if descending else sub.c.row_count.asc(),*(column.asc() for column in sub.c if column.key!="row_count"))

def group_count_page(session,statement,fields,*,offset=0,limit=20,minimum_count=1,descending=True):
    if type(offset) is not int or not 0<=offset<=1000000 or type(limit) is not int or not 1<=limit<=1000: raise ValueError("Invalid page")
    result=session.execute(group_count_ordered(statement,fields,minimum_count=minimum_count,descending=descending).offset(offset).limit(limit+1)).mappings()
    try:rows=result.all()
    finally:result.close()
    return {"rows":tuple(dict(r) for r in rows[:limit]),"more":len(rows)>limit}

def group_count_between(statement,fields,minimum,maximum):
    if type(maximum) is not int or type(minimum) is not int or not 1<=minimum<=maximum: raise ValueError("Invalid interval")
    sub=group_counts(statement,fields,minimum_count=minimum).subquery()
    return select(sub).where(sub.c.row_count<=maximum)

def group_count_distinct(statement,fields,value):
    source=statement.subquery()
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=20 or len(set(fields))!=len(fields) or value not in source.c or any(k not in source.c or k=="row_count" for k in fields): raise ValueError("Invalid columns")
    cols=[source.c[k] for k in fields]
    return select(*cols,func.count(func.distinct(source.c[value])).label("row_count")).group_by(*cols)

def group_count_share(session,statement,fields,**options):
    rows=group_count_rows(session,statement,fields,**options)
    total=sum(r["row_count"] for r in rows)
    return tuple({"group":{k:v for k,v in r.items() if k!="row_count"},"count":r["row_count"],"share":r["row_count"]/total} for r in rows)

def group_count_require_unique(session,statement,fields):
    if group_count_total(session,statement,fields,minimum_count=2): raise ValueError("Duplicate group")
    return True

def group_count_summary(session,statement,fields,**options):
    rows=group_count_rows(session,statement,fields,**options)
    counts=[r["row_count"] for r in rows]
    return {"groups":len(counts),"rows":sum(counts),"minimum":min(counts,default=None),"maximum":max(counts,default=None)}
