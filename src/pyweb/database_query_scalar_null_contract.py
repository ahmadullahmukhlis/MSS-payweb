"""Distinguish absent rows from null values without widening query bounds."""
from sqlalchemy import inspect

def scalar_or_missing(query,column):
    if not isinstance(column,str) or not column or column not in inspect(query.model).column_attrs:
        raise ValueError("Unknown mapped column")
    stmt=query._select().with_only_columns(getattr(query.model,column),maintain_column_froms=True)
    clause=stmt._limit_clause
    if clause is None:
        stmt=stmt.limit(2)
    else:
        value=getattr(clause,"value",None)
        if type(value) is not int or value<0:
            raise ValueError("Scalar query requires a literal non-negative limit")
        if value==0:
            return {"found":False,"value":None}
        stmt=stmt.limit(min(value,2))
    rows=list(query.session.execute(stmt))
    if len(rows)>1:
        raise ValueError("Multiple matching records")
    return {"found":bool(rows),"value":rows[0][0] if rows else None}

def scalar_state(result):
    if not result["found"]:return "missing"
    return "null" if result["value"] is None else "value"

def scalar_exists(query,column):
    return scalar_or_missing(query,column)["found"]

def scalar_default_missing(query,column,default=None):
    result=scalar_or_missing(query,column)
    return result["value"] if result["found"] else default

def scalar_default_null(query,column,default=None):
    result=scalar_or_missing(query,column)
    return default if result["value"] is None else result["value"]

def require_scalar(query,column):
    result=scalar_or_missing(query,column)
    if not result["found"]:raise LookupError("Scalar row missing")
    return result["value"]

def require_nonnull_scalar(query,column):
    value=require_scalar(query,column)
    if value is None:raise ValueError("Scalar is null")
    return value

def scalar_matches(query,column,expected):
    result=scalar_or_missing(query,column)
    return result["found"] and result["value"]==expected

def scalar_is_null(query,column):
    return scalar_state(scalar_or_missing(query,column))=="null"

def scalar_report(query,column):
    result=scalar_or_missing(query,column)
    return {"column":column,"state":scalar_state(result),"found":result["found"],"value":result["value"]}

def map_scalar(query,column,transform,*,default=None):
    if not callable(transform):raise TypeError("Expected transform")
    result=scalar_or_missing(query,column)
    return transform(result["value"]) if result["found"] else default

def scalar_is_missing(query,column):
    return not scalar_exists(query,column)

def scalar_has_value(query,column):
    return scalar_state(scalar_or_missing(query,column))=='value'

def assert_scalar_missing(query,column):
    if not scalar_is_missing(query,column): raise AssertionError('Expected missing row')
    return True

def assert_scalar_null(query,column):
    if not scalar_is_null(query,column): raise AssertionError('Expected null value')
    return True

def assert_scalar_equals(query,column,expected):
    if not scalar_matches(query,column,expected): raise AssertionError('Unexpected scalar')
    return True

def scalar_require_state(query,column,state):
    if state not in ('missing','null','value'): raise ValueError('Invalid state')
    result=scalar_or_missing(query,column)
    if scalar_state(result)!=state: raise ValueError('Unexpected scalar state')
    return result

def scalar_map_nonnull(query,column,transform,*,default=None):
    from .orm_tools import sync_call
    if not callable(transform): raise TypeError('Expected transform')
    result=scalar_or_missing(query,column)
    return sync_call(transform,result['value']) if scalar_state(result)=='value' else default

def scalar_or_else(query,column,fallback):
    from .orm_tools import sync_call
    if not callable(fallback): raise TypeError('Expected fallback')
    result=scalar_or_missing(query,column)
    return result['value'] if result['found'] else sync_call(fallback)

def scalar_compare(query,column,predicate):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError('Expected predicate')
    result=scalar_or_missing(query,column)
    return result['found'] and sync_call(predicate,result['value']) is True

def scalar_batch_report(queries,column,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid query budget')
    rows=tuple(islice(queries,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many queries')
    return tuple(scalar_report(q,column) for q in rows)

def validate_scalar_result(result):
    if not isinstance(result,dict) or set(result)!={"found","value"} or type(result["found"]) is not bool or (not result["found"] and result["value"] is not None): raise ValueError("Invalid scalar result")
    return dict(result)

def scalar_matches_strict(query,column,expected):
    r=validate_scalar_result(scalar_or_missing(query,column))
    return r["found"] and type(r["value"]) is type(expected) and r["value"]==expected

def scalar_require_type(query,column,expected_type):
    if not isinstance(expected_type,type): raise TypeError("Expected type")
    value=require_scalar(query,column)
    if type(value) is not expected_type: raise TypeError("Unexpected scalar type")
    return value

def scalar_require_predicate(query,column,predicate):
    if not scalar_compare(query,column,predicate): raise ValueError("Scalar predicate failed")
    return True

def scalar_result_map(result,transform):
    from .orm_tools import sync_call
    r=validate_scalar_result(result)
    if not callable(transform): raise TypeError("Expected transform")
    return {"found":True,"value":sync_call(transform,r["value"])} if r["found"] else r

def scalar_result_coalesce(results,default=None):
    from itertools import islice
    rows=tuple(islice(results,1001))
    if len(rows)>1000: raise ValueError("Too many results")
    for r in map(validate_scalar_result,rows):
        if r["found"] and r["value"] is not None: return r["value"]
    return default

def scalar_state_counts(results):
    from itertools import islice
    rows=tuple(islice(results,1001))
    if len(rows)>1000: raise ValueError("Too many results")
    counts={"missing":0,"null":0,"value":0}
    for r in rows: counts[scalar_state(validate_scalar_result(r))]+=1
    return counts

def scalar_result_changed(before,after):
    a,b=map(validate_scalar_result,(before,after))
    return a["found"]!=b["found"] or type(a["value"]) is not type(b["value"]) or a["value"]!=b["value"]

def scalar_result_require_state(result,state):
    if state not in ("missing","null","value"): raise ValueError("Invalid state")
    r=validate_scalar_result(result)
    if scalar_state(r)!=state: raise ValueError("Unexpected state")
    return r

def scalar_result_partition(results):
    from itertools import islice
    rows=tuple(islice(results,1001))
    if len(rows)>1000: raise ValueError("Too many results")
    groups={"missing":[],"null":[],"value":[]}
    for i,r in enumerate(rows): groups[scalar_state(validate_scalar_result(r))].append(i)
    return {k:tuple(v) for k,v in groups.items()}

def scalar_result_validate(result):
    if not isinstance(result,dict) or set(result)!={"found","value"} or type(result["found"]) is not bool or not result["found"] and result["value"] is not None:raise ValueError("Invalid scalar result")
    return dict(result)

def scalar_type_contract(expected,*,allow_null=False,allow_missing=False):
    if not isinstance(expected,type) or type(allow_null) is not bool or type(allow_missing) is not bool:raise ValueError("Invalid scalar contract")
    return {"expected":expected,"allow_null":allow_null,"allow_missing":allow_missing}

def scalar_validate_type(result,contract):
    result=scalar_result_validate(result);contract=scalar_type_contract(**contract);state=scalar_state(result)
    if state=="missing" and not contract["allow_missing"] or state=="null" and not contract["allow_null"] or state=="value" and type(result["value"]) is not contract["expected"]:raise ValueError("Scalar contract mismatch")
    return result

def scalar_checked(query,column,contract):
    return scalar_validate_type(scalar_or_missing(query,column),contract)

def scalar_checked_transform(query,column,contract,transform):
    from .orm_tools import sync_call
    result=scalar_checked(query,column,contract)
    return sync_call(transform,result["value"]) if scalar_state(result)=="value" else None

def scalar_contract_batch(queries,column,contract,*,maximum=100):
    rows=scalar_batch_report(queries,column,maximum=maximum)
    return tuple(scalar_validate_type({"found":r["found"],"value":r["value"]},contract) for r in rows)

def scalar_contract_counts(results,contract):
    from collections import Counter
    return dict(Counter(scalar_state(scalar_validate_type(r,contract)) for r in results))

def scalar_contract_match(left,right):
    a,b=map(scalar_result_validate,(left,right))
    return a["found"]==b["found"] and type(a["value"]) is type(b["value"]) and a["value"]==b["value"]

def scalar_authorized(query,column,contract,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,column) is not True:raise PermissionError("Scalar denied")
    return scalar_checked(query,column,contract)

def scalar_contract_report(query,column,contract):
    result=scalar_checked(query,column,contract)
    return {"column":column,"state":scalar_state(result),"type":type(result["value"]).__name__ if result["found"] else None}


async def scalar_async_or_missing(query,column):
    """Read at most two scoped rows without losing an explicit zero limit."""
    from .orm_async_query import AsyncQuery
    from .database_async_session import _bounded_select
    if not isinstance(query,AsyncQuery):raise TypeError("Expected AsyncQuery")
    if not isinstance(column,str) or column not in inspect(query.model).column_attrs:
        raise ValueError("Unknown mapped column")
    if column in set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}:
        raise PermissionError("Column denied")
    stmt=query._scoped().with_only_columns(getattr(query.model,column),maintain_column_froms=True)
    stmt=_bounded_select(stmt,1)
    result=await query.session.execute(stmt)
    try:
        rows=result.fetchmany(2)
        if len(rows)>1:raise ValueError("Multiple matching records")
        return {"found":bool(rows),"value":rows[0][0] if rows else None}
    finally:result.close()
