from sqlalchemy import inspect
from itertools import islice

def project(query,columns,*,max_rows=1000,max_columns=128):
    if type(max_rows) is not int or not 1<=max_rows<=10000 or type(max_columns) is not int or not 1<=max_columns<=1000 or isinstance(columns,(str,bytes)):
        raise ValueError("Invalid projection budget")
    try: names=tuple(islice(columns,max_columns+1))
    except TypeError as exc: raise ValueError("Invalid column inventory") from exc
    if not 1<=len(names)<=max_columns or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names) or not set(names)<=set(inspect(query.model).column_attrs.keys()):
        raise ValueError("Invalid projection")
    stmt=query._select().with_only_columns(*(getattr(query.model,n) for n in names),maintain_column_froms=True)
    clause=stmt._limit_clause
    if clause is None: stmt=stmt.limit(max_rows+1)
    else:
        value=getattr(clause,"value",None)
        if type(value) is not int or value<0: raise ValueError("Invalid query limit")
        if value==0: return []
        stmt=stmt.limit(min(value,max_rows+1))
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

def project_mapping(query,key,value,*,max_rows=1000,duplicates='error'):
    if duplicates not in ('error','first','last'):raise ValueError('Invalid duplicate policy')
    result={}
    for k,v in project_pairs(query,key,value,max_rows=max_rows):
        if k in result:
            if duplicates=="error":raise ValueError("Duplicate projection key")
            if duplicates=="first":continue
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

def project_grouped(query,key,columns,*,max_rows=1000):
    names=projection_names(query,[key,*columns]);result={}
    for row in project(query,names,max_rows=max_rows): result.setdefault(row[key],[]).append({c:row[c] for c in names if c!=key})
    return result

def project_distinct(query,column,*,max_rows=1000):
    return tuple(dict.fromkeys(project_values(query,column,max_rows=max_rows)))

def project_counts(query,column,*,max_rows=1000):
    from collections import Counter
    return dict(Counter(project_values(query,column,max_rows=max_rows)))

def project_sum(query,column,*,max_rows=1000):
    values=project_values(query,column,max_rows=max_rows)
    return sum(v for v in values if v is not None)

def project_min(query,column,*,max_rows=1000):
    return min((v for v in project_values(query,column,max_rows=max_rows) if v is not None),default=None)

def project_max(query,column,*,max_rows=1000):
    return max((v for v in project_values(query,column,max_rows=max_rows) if v is not None),default=None)

def project_average(query,column,*,max_rows=1000):
    values=[v for v in project_values(query,column,max_rows=max_rows) if v is not None]
    return sum(values)/len(values) if values else None

def project_index(query,key,columns,*,max_rows=1000):
    names=projection_names(query,[key,*columns]);result={}
    for row in project(query,names,max_rows=max_rows):
        if row[key] in result: raise ValueError('Duplicate projection key')
        result[row[key]]={c:row[c] for c in names if c!=key}
    return result

def project_nonnull_values(query,column,*,max_rows=1000):
    return tuple(v for v in project_values(query,column,max_rows=max_rows) if v is not None)

def project_tuples(query,columns,*,max_rows=1000):
    names=projection_names(query,columns)
    return tuple(tuple(row[n] for n in names) for row in project(query,names,max_rows=max_rows))

def project_count(query,columns,*,max_rows=1000):
    return len(bounded_projection(query,columns,max_rows=max_rows))

def project_null_count(query,column,*,max_rows=1000):
    return sum(v is None for v in project_values(query,column,max_rows=max_rows))

def project_nonnull_count(query,column,*,max_rows=1000):
    return len(project_nonnull_values(query,column,max_rows=max_rows))

def project_median(query,column,*,max_rows=1000):
    from statistics import median
    rows=project_nonnull_values(query,column,max_rows=max_rows)
    return median(rows) if rows else None

def project_group_counts(query,key,*,max_rows=1000):
    return project_counts(query,key,max_rows=max_rows)

def project_group_sum(query,key,column,*,max_rows=1000):
    return {k:sum(row[column] for row in rows if row[column] is not None) for k,rows in project_grouped(query,key,[column],max_rows=max_rows).items()}

def project_group_average(query,key,column,*,max_rows=1000):
    result={}
    for k,rows in project_grouped(query,key,[column],max_rows=max_rows).items():
        values=[r[column] for r in rows if r[column] is not None]
        result[k]=sum(values)/len(values) if values else None
    return result

def project_unique_rows(query,columns,*,max_rows=1000):
    names=projection_names(query,columns);rows=project(query,names,max_rows=max_rows)
    seen=set();result=[]
    for row in rows:
        key=tuple(row[n] for n in names)
        if key not in seen: seen.add(key);result.append(row)
    return result

def project_require_unique(query,columns,*,max_rows=1000):
    rows=project_tuples(query,columns,max_rows=max_rows)
    if len(set(rows))!=len(rows): raise ValueError('Duplicate projected row')
    return rows

def project_partition_nulls(query,column,*,max_rows=1000):
    rows=project_values(query,column,max_rows=max_rows)
    return {'nonnull':tuple(v for v in rows if v is not None),'null_count':sum(v is None for v in rows)}
