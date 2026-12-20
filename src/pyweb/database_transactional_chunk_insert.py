from sqlalchemy import inspect
from itertools import islice

def insert_rows(session,model,rows,*,allowed,max_rows=1000,required=()):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row budget")
    def fields(values):
        if isinstance(values,(str,bytes)):raise ValueError("Invalid field allowlist")
        raw=tuple(islice(values,1001))
        if len(raw)>1000 or any(not isinstance(n,str) or not n for n in raw):raise ValueError("Invalid field allowlist")
        return set(raw)
    permitted,required=fields(allowed),fields(required)
    if not permitted or not permitted<=set(inspect(model).column_attrs.keys()) or not required<=permitted:raise ValueError("Invalid field allowlist")
    validated=[]
    for values in rows:
        if len(validated)>=max_rows:raise ValueError("Row budget exceeded")
        if not isinstance(values,dict) or not set(values)<=permitted or not required<=values.keys():raise ValueError("Invalid row fields")
        validated.append(dict(values))
    records=[model(**values) for values in validated]
    session.add_all(records)
    session.flush()
    return records

def validate_row_budget(max_rows):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row budget")
    return max_rows

def mapped_fields(model):
    return tuple(inspect(model).column_attrs.keys())

def validate_fields(model,allowed):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not allowed or len(allowed)>100 or any(not isinstance(k,str) for k in allowed) or len(set(allowed))!=len(allowed) or not set(allowed)<=set(mapped_fields(model)):raise ValueError("Invalid field allowlist")
    return frozenset(allowed)

def prepare_rows(model,rows,*,allowed,required=(),max_rows=1000):
    validate_row_budget(max_rows)
    permitted=validate_fields(model,allowed);required=frozenset(required)
    if not required<=permitted:raise ValueError("Required fields outside allowlist")
    result=[]
    for row in rows:
        if len(result)>=max_rows:raise ValueError("Row budget exceeded")
        if not isinstance(row,dict) or not required<=row.keys()<=permitted:raise ValueError("Invalid row fields")
        result.append(dict(row))
    return tuple(result)

def row_field_counts(rows):
    from collections import Counter
    return dict(Counter(k for row in rows for k in row))

def require_unique_field(rows,field):
    seen=set()
    for row in rows:
        if field not in row or row[field] is None or row[field] in seen:raise ValueError("Missing or duplicate row key")
        seen.add(row[field])
    return rows

def prepare_insert_report(model,rows,**options):
    prepared=prepare_rows(model,rows,**options)
    return {"rows":prepared,"count":len(prepared),"fields":row_field_counts(prepared)}

def insert_checked(session,model,rows,*,allowed,required=(),max_rows=1000):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    prepared=prepare_rows(model,rows,allowed=allowed,required=required,max_rows=max_rows)
    return insert_rows(session,model,prepared,allowed=allowed,max_rows=max_rows)

def insert_unique_rows(session,model,rows,*,allowed,key,max_rows=1000):
    prepared=prepare_rows(model,rows,allowed=allowed,required=[key],max_rows=max_rows)
    require_unique_field(prepared,key)
    return insert_checked(session,model,prepared,allowed=allowed,required=[key],max_rows=max_rows)

def insert_report(session,model,rows,**options):
    records=insert_checked(session,model,rows,**options)
    return {"inserted":len(records),"records":records}

