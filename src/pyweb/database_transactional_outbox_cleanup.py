from sqlalchemy import inspect,select,delete

def cleanup(session,model,predicate,*,limit=100,confirm=False):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid limit")
    keys=inspect(model).primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    key=keys[0]
    ids=list(session.scalars(select(key).where(predicate).order_by(key).limit(limit)))
    if confirm is not True or not ids:return {"selected":len(ids),"deleted":0}
    return {"selected":len(ids),"deleted":session.execute(delete(model).where(key.in_(ids),predicate)).rowcount}
