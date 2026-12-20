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
