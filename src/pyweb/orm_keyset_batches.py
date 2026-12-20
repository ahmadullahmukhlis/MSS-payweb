from sqlalchemy import inspect
from itertools import islice

def batches(model,session,*,size=100,after=None,predicates=(),descending=False,max_batches=None):
    if type(size) is not int or not 1<=size<=1000 or type(descending) is not bool or (max_batches is not None and (type(max_batches) is not int or not 1<=max_batches<=100000)):raise ValueError("Invalid batch policy")
    if isinstance(predicates,(str,bytes)):raise ValueError("Invalid predicates")
    predicates=tuple(islice(predicates,101))
    if len(predicates)>100:raise ValueError("Too many predicates")
    mapper=inspect(model)
    keys=mapper.primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    key=keys[0];attr=mapper.get_property_by_column(key).key
    emitted=0
    while max_batches is None or emitted<max_batches:
        query=model.query(session).filter(*predicates)
        if after is not None:query=query.filter(key<after if descending else key>after)
        rows=list(session.scalars(query._select().order_by(None).order_by(key.desc() if descending else key.asc()).limit(size)))
        if not rows:break
        after=getattr(rows[-1],attr)
        emitted+=1
        yield rows
        if len(rows)<size:break
