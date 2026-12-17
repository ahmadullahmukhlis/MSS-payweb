from sqlalchemy import inspect
def project(query,columns,*,max_rows=1000):
    names=tuple(columns)
    if type(max_rows) is not int or not 1<=max_rows<=10000 or not names or len(set(names))!=len(names) or not set(names)<=set(inspect(query.model).column_attrs.keys()):raise ValueError("Invalid projection")
    stmt=query._select().with_only_columns(*(getattr(query.model,n) for n in names)).limit(max_rows+1)
    rows=list(query.session.execute(stmt))
    if len(rows)>max_rows:raise ValueError("Projection exceeds row budget")
    return [dict(zip(names,row)) for row in rows]

def projection_names(query,columns):
    from itertools import islice
    names=tuple(islice(columns,101))
    if not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names) or not set(names)<=set(inspect(query.model).column_attrs.keys()):raise ValueError("Invalid projection columns")
    return names

def bounded_projection(query,columns,*,max_rows=1000):
    return project(query,projection_names(query,columns),max_rows=max_rows)

def project_values(query,column,*,max_rows=1000):
    return [row[column] for row in bounded_projection(query,[column],max_rows=max_rows)]

def project_pairs(query,key,value,*,max_rows=1000):
    if key==value:raise ValueError("Distinct columns required")
    return [(row[key],row[value]) for row in bounded_projection(query,[key,value],max_rows=max_rows)]

def project_mapping(query,key,value,*,max_rows=1000):
    result={}
    for k,v in project_pairs(query,key,value,max_rows=max_rows):
        if k in result:raise ValueError("Duplicate projection key")
        result[k]=v
    return result

def project_one(query,columns):
    rows=bounded_projection(query,columns,max_rows=1)
    if len(rows)!=1:raise ValueError("Expected exactly one row")
    return rows[0]

def project_optional(query,columns):
    rows=bounded_projection(query,columns,max_rows=1)
    return rows[0] if rows else None

def projection_null_counts(rows,columns):
    names=tuple(columns)
    result=dict.fromkeys(names,0)
    for row in rows:
        for name in names:result[name]+=row[name] is None
    return result

def projection_report(query,columns,*,max_rows=1000):
    names=projection_names(query,columns)
    rows=project(query,names,max_rows=max_rows)
    return {"rows":rows,"count":len(rows),"columns":names,"nulls":projection_null_counts(rows,names)}

def require_nonnull_projection(query,columns,*,max_rows=1000):
    report=projection_report(query,columns,max_rows=max_rows)
    if any(report["nulls"].values()):raise ValueError("Unexpected null in projection")
    return report["rows"]
