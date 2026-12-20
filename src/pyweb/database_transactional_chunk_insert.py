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
