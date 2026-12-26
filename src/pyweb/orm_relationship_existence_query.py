from sqlalchemy import select
def relationship_exists(child,foreign_key,parent_key,*,predicate=None,negate=False):
    if type(negate) is not bool: raise ValueError("Invalid negate flag")
    query=select(1).select_from(child).where(foreign_key==parent_key)
    if predicate is not None: query=query.where(predicate)
    expression=query.correlate_except(child).exists()
    return ~expression if negate else expression

from sqlalchemy import and_,or_

def relationship_key_pairs(child_keys,parent_keys):
    if not isinstance(child_keys,(list,tuple)) or not isinstance(parent_keys,(list,tuple)) or not 1<=len(child_keys)<=16 or len(child_keys)!=len(parent_keys):
        raise ValueError("Invalid composite keys")
    from sqlalchemy.sql.elements import ColumnElement
    if any(not isinstance(v,ColumnElement) and not hasattr(v,"__clause_element__") for v in (*child_keys,*parent_keys)):
        raise TypeError("SQL columns required")
    return tuple(zip(child_keys,parent_keys,strict=True))

def relationship_composite_exists(child,child_keys,parent_keys,*,predicate=None,negate=False):
    if type(negate) is not bool: raise ValueError("Invalid negate flag")
    pairs=relationship_key_pairs(child_keys,parent_keys)
    query=select(1).select_from(child).where(*(left==right for left,right in pairs))
    if predicate is not None: query=query.where(predicate)
    expr=query.correlate_except(child).exists()
    return ~expr if negate else expr

def relationship_composite_filter(statement,child,child_keys,parent_keys,**options):
    return statement.where(relationship_composite_exists(child,child_keys,parent_keys,**options))

def relationship_composite_projection(statement,child,child_keys,parent_keys,*,label,predicate=None):
    if not isinstance(label,str) or not label.isidentifier() or len(label)>63:
        raise ValueError("Invalid label")
    return statement.add_columns(relationship_composite_exists(child,child_keys,parent_keys,predicate=predicate).label(label))

def relationship_composite_missing(statement,child,child_keys,parent_keys,*,predicate=None):
    return relationship_composite_filter(statement,child,child_keys,parent_keys,predicate=predicate,negate=True)

def relationship_existence_specs(specifications):
    if not isinstance(specifications,dict) or not 1<=len(specifications)<=32:
        raise ValueError("Invalid relationship selection")
    result={}
    for name,spec in specifications.items():
        if not isinstance(name,str) or not name.isidentifier() or len(name)>63 or not isinstance(spec,(tuple,list)) or len(spec)!=4:
            raise ValueError("Invalid relationship spec")
        child,child_keys,parent_keys,predicate=spec
        result[name]=relationship_composite_exists(child,child_keys,parent_keys,predicate=predicate)
    return result

def relationship_composite_all(statement,specifications):
    return statement.where(*relationship_existence_specs(specifications).values())

def relationship_composite_any(statement,specifications):
    return statement.where(or_(*relationship_existence_specs(specifications).values()))

def relationship_composite_flags(statement,specifications):
    expressions=relationship_existence_specs(specifications)
    return statement.add_columns(*(expr.label(k) for k,expr in expressions.items()))

def relationship_authorized_flags(statement,specifications,*,actor,authorize):
    from .orm_tools import sync_call
    expressions=relationship_existence_specs(specifications)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in expressions):
        raise PermissionError("Relationship denied")
    return statement.add_columns(*(expr.label(k) for k,expr in expressions.items()))


async def relationship_async_authorized_flags(statement,specifications,*,actor,authorize):
    """Authorize every named relationship before exposing existence flags."""
    from inspect import isawaitable
    expressions=relationship_existence_specs(specifications)
    if actor is None or not callable(authorize):raise PermissionError("Relationship denied")
    for name in expressions:
        decision=authorize(actor,name)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Relationship denied")
    return statement.add_columns(*(expr.label(name) for name,expr in expressions.items()))
