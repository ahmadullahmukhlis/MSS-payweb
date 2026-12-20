from sqlalchemy import select,func
def relationship_count(child,foreign_key,parent_key,*,predicate=None):
    query=select(func.count()).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: query=query.where(predicate)
    return query.correlate_except(child).scalar_subquery()
