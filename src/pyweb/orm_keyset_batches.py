from sqlalchemy import inspect

def batches(model,session,*,size=100,after=None,predicates=()):
    if type(size) is not int or not 1<=size<=1000: raise ValueError("Invalid batch size")
    keys=inspect(model).primary_key
    if len(keys)!=1: raise ValueError("Single primary key required")
    key=keys[0]
    attr=inspect(model).get_property_by_column(key).key
    while True:
        query=model.query(session).filter(*predicates)
        if after is not None: query=query.filter(key>after)
        rows=list(session.scalars(query._select().order_by(key).limit(size)))
        if not rows: break
        after=getattr(rows[-1],attr)
        yield rows
        if len(rows)<size: break
