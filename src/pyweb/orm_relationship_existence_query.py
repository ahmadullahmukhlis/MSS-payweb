from sqlalchemy import select
def relationship_exists(child,foreign_key,parent_key,*,predicate=None,negate=False):
    if type(negate) is not bool: raise ValueError("Invalid negate flag")
    query=select(1).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: query=query.where(predicate)
    expression=query.correlate_except(child).exists()
    return ~expression if negate else expression
