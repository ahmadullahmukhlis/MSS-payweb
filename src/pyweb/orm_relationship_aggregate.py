from sqlalchemy import select,func
def relationship_aggregate(child,foreign_key,parent_key,value,operation,*,predicate=None):
    if operation not in ("sum","avg","min","max"): raise ValueError("Unsupported aggregate")
    q=select(getattr(func,operation)(value)).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: q=q.where(predicate)
    return q.correlate_except(child).scalar_subquery()

def relationship_count(child,foreign_key,parent_key,*,predicate=None):
    q=select(func.count()).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: q=q.where(predicate)
    return q.correlate_except(child).scalar_subquery()

def relationship_distinct_count(child,foreign_key,parent_key,value,*,predicate=None):
    q=select(func.count(func.distinct(value))).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: q=q.where(predicate)
    return q.correlate_except(child).scalar_subquery()

def relationship_sum_default(child,foreign_key,parent_key,value,*,default=0,predicate=None):
    return func.coalesce(relationship_aggregate(child,foreign_key,parent_key,value,"sum",predicate=predicate),default)

def relationship_aggregate_columns(child,foreign_key,parent_key,fields,*,predicate=None):
    if not isinstance(fields,dict) or not 1<=len(fields)<=50 or any(not isinstance(k,str) or not k.isidentifier() for k in fields): raise ValueError("Invalid aggregate aliases")
    return tuple(relationship_aggregate(child,foreign_key,parent_key,value,op,predicate=predicate).label(k) for k,(value,op) in fields.items())

def relationship_has_at_least(child,foreign_key,parent_key,count,*,predicate=None):
    if type(count) is not int or count<0: raise ValueError("Invalid count")
    return relationship_count(child,foreign_key,parent_key,predicate=predicate)>=count

def relationship_has_at_most(child,foreign_key,parent_key,count,*,predicate=None):
    if type(count) is not int or count<0: raise ValueError("Invalid count")
    return relationship_count(child,foreign_key,parent_key,predicate=predicate)<=count

def relationship_count_between(child,foreign_key,parent_key,minimum,maximum,*,predicate=None):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError("Invalid count")
    return relationship_count(child,foreign_key,parent_key,predicate=predicate).between(minimum,maximum)

def relationship_empty(child,foreign_key,parent_key,*,predicate=None):
    return relationship_has_at_most(child,foreign_key,parent_key,0,predicate=predicate)

def relationship_aggregate_filter(statement,child,foreign_key,parent_key,value,operation,minimum,*,predicate=None):
    return statement.where(relationship_aggregate(child,foreign_key,parent_key,value,operation,predicate=predicate)>=minimum)

def relationship_order_by_count(statement,child,foreign_key,parent_key,*,descending=True,predicate=None):
    if type(descending) is not bool: raise ValueError("Invalid direction")
    expr=relationship_count(child,foreign_key,parent_key,predicate=predicate)
    return statement.order_by(expr.desc() if descending else expr.asc())


def relationship_composite_aggregate(child,keys,operation,*,value=None,predicate=None):
    """Correlate all parent key columns, including tenant boundaries."""
    if not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=16 or any(not isinstance(pair,(list,tuple)) or len(pair)!=2 for pair in keys):
        raise ValueError("Invalid relationship keys")
    if operation not in ("count","sum","avg","min","max","count_distinct"):
        raise ValueError("Unsupported aggregate")
    if operation!="count" and value is None:raise ValueError("Aggregate value required")
    expression=func.count() if operation=="count" and value is None else (
        func.count(func.distinct(value)) if operation=="count_distinct" else getattr(func,operation)(value))
    statement=select(expression).select_from(child).where(*(foreign==parent for foreign,parent in keys))
    if predicate is not None:statement=statement.where(predicate)
    return statement.correlate_except(child).scalar_subquery()
