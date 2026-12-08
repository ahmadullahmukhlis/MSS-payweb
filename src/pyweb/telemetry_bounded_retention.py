from sqlalchemy import inspect,select,delete

def prune(db,model,*,timestamp_column,before,limit=500,confirmed=False):
    mapper=inspect(model)
    keys=mapper.primary_key
    if len(keys)!=1 or timestamp_column not in mapper.column_attrs or type(limit) is not int or not 1<=limit<=5000:raise ValueError("Invalid retention selection")
    key=keys[0]
    timestamp=getattr(model,timestamp_column)
    with db.transaction() as s:
        ids=list(s.scalars(select(key).where(timestamp<before).order_by(timestamp,key).limit(limit)))
        count=0
        if confirmed is True and ids:
            count=s.execute(delete(model).where(key.in_(ids),timestamp<before)).rowcount
        return {"selected":len(ids),"deleted":count}
