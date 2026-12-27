from sqlalchemy import select,func
def relationship_count(child,foreign_key,parent_key,*,predicate=None):
    query=select(func.count()).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: query=query.where(predicate)
    return query.correlate_except(child).scalar_subquery()

def _relationship_key_pairs(child_keys,parent_keys):
    from sqlalchemy.sql.elements import ColumnElement
    if not isinstance(child_keys,(list,tuple)) or not isinstance(parent_keys,(list,tuple)) or not 1<=len(child_keys)<=16 or len(child_keys)!=len(parent_keys):
        raise ValueError("Invalid composite keys")
    if any(not isinstance(v,ColumnElement) and not hasattr(v,"__clause_element__") for v in (*child_keys,*parent_keys)):
        raise TypeError("SQL columns required")
    return tuple(zip(child_keys,parent_keys,strict=True))

def composite_relationship_count(child,child_keys,parent_keys,*,predicate=None,distinct=None):
    pairs=_relationship_key_pairs(child_keys,parent_keys)
    expr=func.count() if distinct is None else func.count(func.distinct(distinct))
    stmt=select(expr).select_from(child).where(*(left==right for left,right in pairs))
    if predicate is not None: stmt=stmt.where(predicate)
    return stmt.correlate_except(child).scalar_subquery()

def composite_count_threshold(count,operator,value):
    if type(value) is not int or not 0<=value<2**63 or operator not in ("eq","ne","lt","le","gt","ge"):
        raise ValueError("Invalid count threshold")
    import operator as ops
    return getattr(ops,operator)(count,value)

def composite_count_filter(statement,child,child_keys,parent_keys,*,operator="ge",value=1,predicate=None,distinct=None):
    count=composite_relationship_count(child,child_keys,parent_keys,predicate=predicate,distinct=distinct)
    return statement.where(composite_count_threshold(count,operator,value))

def composite_count_between(statement,child,child_keys,parent_keys,minimum,maximum,*,predicate=None,distinct=None):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum<2**63:
        raise ValueError("Invalid count range")
    count=composite_relationship_count(child,child_keys,parent_keys,predicate=predicate,distinct=distinct)
    return statement.where(count.between(minimum,maximum))

def composite_count_projection(statement,child,child_keys,parent_keys,*,label,predicate=None,distinct=None):
    if not isinstance(label,str) or not label.isidentifier() or len(label)>63:
        raise ValueError("Invalid label")
    return statement.add_columns(composite_relationship_count(child,child_keys,parent_keys,predicate=predicate,distinct=distinct).label(label))

def composite_count_order(statement,child,child_keys,parent_keys,*,descending=True,predicate=None,distinct=None):
    if type(descending) is not bool: raise ValueError("Invalid direction")
    expr=composite_relationship_count(child,child_keys,parent_keys,predicate=predicate,distinct=distinct)
    return statement.order_by(expr.desc() if descending else expr.asc())

def composite_count_registry(specifications):
    if not isinstance(specifications,dict) or not 1<=len(specifications)<=32: raise ValueError("Invalid count registry")
    result={}
    for name,spec in specifications.items():
        if not isinstance(name,str) or not name.isidentifier() or len(name)>63 or not isinstance(spec,(tuple,list)) or len(spec) not in (4,5): raise ValueError("Invalid count spec")
        child,child_keys,parent_keys,predicate=spec[:4]
        distinct=spec[4] if len(spec)==5 else None
        result[name]=composite_relationship_count(child,child_keys,parent_keys,predicate=predicate,distinct=distinct)
    return result

def composite_counts_projection(statement,specifications):
    return statement.add_columns(*(v.label(k) for k,v in composite_count_registry(specifications).items()))

def composite_counts_filter(statement,specifications,thresholds):
    rows=composite_count_registry(specifications)
    if not isinstance(thresholds,dict) or not thresholds or not thresholds.keys()<=rows.keys() or any(not isinstance(v,(tuple,list)) or len(v)!=2 for v in thresholds.values()):
        raise ValueError("Invalid thresholds")
    return statement.where(*(composite_count_threshold(rows[k],*v) for k,v in thresholds.items()))

def composite_counts_authorized(statement,specifications,*,actor,authorize):
    from .orm_tools import sync_call
    rows=composite_count_registry(specifications)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows):
        raise PermissionError("Relationship count denied")
    return statement.add_columns(*(v.label(k) for k,v in rows.items()))
