from sqlalchemy import inspect

def insert_rows(session,model,rows,*,allowed,max_rows=1000):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row budget")
    permitted=set(allowed)
    if not permitted or not permitted<=set(inspect(model).column_attrs.keys()):raise ValueError("Invalid field allowlist")
    records=[]
    for values in rows:
        if len(records)>=max_rows:raise ValueError("Row budget exceeded")
        if not isinstance(values,dict) or not set(values)<=permitted:raise ValueError("Invalid row fields")
        records.append(model(**values))
    session.add_all(records)
    session.flush()
    return records
