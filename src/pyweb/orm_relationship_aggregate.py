from sqlalchemy import select,func
def relationship_aggregate(child,foreign_key,parent_key,value,operation,*,predicate=None):
    if operation not in ("sum","avg","min","max"): raise ValueError("Unsupported aggregate")
    q=select(getattr(func,operation)(value)).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: q=q.where(predicate)
    return q.correlate_except(child).scalar_subquery()
