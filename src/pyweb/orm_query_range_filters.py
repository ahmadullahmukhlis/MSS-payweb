from collections.abc import Mapping
from itertools import islice
from decimal import Decimal
from math import isfinite

def _bound(value):
    if value is None:return
    if type(value) is bool or isinstance(value,(float,Decimal)) and not (value.is_finite() if isinstance(value,Decimal) else isfinite(value)):
        raise ValueError("Invalid range value")
    from sqlalchemy.sql.elements import ClauseElement
    if isinstance(value,ClauseElement) or hasattr(value,"__clause_element__"):
        raise ValueError("Expected literal range value")

def _document(value):
    if not isinstance(value,dict) or not {"lower","upper"}<=value.keys() or not value.keys()<={"lower","upper","inclusive_lower","inclusive_upper"}:
        raise ValueError("Invalid range document")
    return range_bounds(**value)

def apply_ranges(statement,columns,ranges):
    if isinstance(ranges,(str,bytes,Mapping)):raise ValueError("Invalid ranges")
    try:rows=tuple(islice(iter(ranges),51))
    except TypeError:raise ValueError("Invalid ranges") from None
    if len(rows)>50 or any(not isinstance(row,(tuple,list)) or len(row)!=3 for row in rows):
        raise ValueError("Invalid range inventory")
    prepared=[]
    for field,lower,upper in rows:
        if not isinstance(field,str) or field not in columns:raise ValueError("Invalid range field")
        prepared.append((field,range_bounds(lower,upper)))
    for field,bounds in prepared:
        if bounds["lower"] is not None:statement=statement.where(columns[field]>=bounds["lower"])
        if bounds["upper"] is not None:statement=statement.where(columns[field]<=bounds["upper"])
    return statement

def range_bounds(lower,upper,*,inclusive_lower=True,inclusive_upper=True):
    if type(inclusive_lower) is not bool or type(inclusive_upper) is not bool or lower is None and upper is None:raise ValueError("Invalid bounds")
    _bound(lower);_bound(upper)
    if lower is not None and upper is not None:
        try:empty=lower>upper or lower==upper and not(inclusive_lower and inclusive_upper)
        except (TypeError,ValueError,ArithmeticError):raise ValueError("Incompatible bounds") from None
        if empty:raise ValueError("Empty range")
    return {"lower":lower,"upper":upper,"inclusive_lower":inclusive_lower,"inclusive_upper":inclusive_upper}

def range_predicate(column,lower,upper,**options):
    from sqlalchemy import and_
    b=range_bounds(lower,upper,**options);conditions=[]
    if lower is not None:conditions.append(column>=lower if b["inclusive_lower"] else column>lower)
    if upper is not None:conditions.append(column<=upper if b["inclusive_upper"] else column<upper)
    return and_(*conditions)

def range_filter(statement,columns,field,lower,upper,**options):
    if not isinstance(field,str) or field not in columns:raise ValueError("Unknown range field")
    return statement.where(range_predicate(columns[field],lower,upper,**options))

def range_contract(schema):
    if not isinstance(schema,dict) or len(schema)>50 or any(not isinstance(k,str) or not k or not isinstance(v,type) for k,v in schema.items()):raise ValueError("Invalid schema")
    return dict(schema)

def range_typed_filters(statement,columns,ranges,schema):
    schema=range_contract(schema)
    if not isinstance(ranges,dict) or not ranges.keys()<=schema.keys():raise ValueError("Invalid ranges")
    prepared=[]
    for k,b in ranges.items():
        if k not in columns:raise ValueError("Unknown range field")
        bounds=_document(b)
        if any(v is not None and type(v) is not schema[k] for v in (bounds["lower"],bounds["upper"])):raise ValueError("Range type mismatch")
        prepared.append((k,bounds))
    for k,bounds in prepared:statement=range_filter(statement,columns,k,**bounds)
    return statement

def range_contains(bounds,value):
    b=_document(bounds)
    if value is None:return False
    _bound(value)
    try:return (b["lower"] is None or value>b["lower"] or b["inclusive_lower"] and value==b["lower"]) and (b["upper"] is None or value<b["upper"] or b["inclusive_upper"] and value==b["upper"])
    except (TypeError,ArithmeticError):raise ValueError("Incompatible range value") from None

def range_intersection(left,right):
    a,b=map(_document,(left,right));lo=[(v["lower"],v["inclusive_lower"]) for v in (a,b) if v["lower"] is not None];hi=[(v["upper"],v["inclusive_upper"]) for v in (a,b) if v["upper"] is not None]
    lower=max((v for v,_ in lo),default=None);upper=min((v for v,_ in hi),default=None)
    try:return range_bounds(lower,upper,inclusive_lower=all(i for v,i in lo if v==lower),inclusive_upper=all(i for v,i in hi if v==upper))
    except ValueError:return None

def range_overlap_filter(statement,start,end,lower,upper,*,inclusive_lower=True,inclusive_upper=True):
    from sqlalchemy import or_
    bounds=range_bounds(lower,upper,inclusive_lower=inclusive_lower,inclusive_upper=inclusive_upper)
    if lower is not None:
        comparison=end>=lower if bounds["inclusive_lower"] else end>lower
        statement=statement.where(or_(end.is_(None),comparison))
    if upper is not None:
        statement=statement.where(start<=upper if bounds["inclusive_upper"] else start<upper)
    return statement

def range_filter_any(statement,column,ranges):
    from sqlalchemy import or_
    if not isinstance(ranges,(list,tuple)) or not 1<=len(ranges)<=50:raise ValueError("Invalid ranges")
    return statement.where(or_(*(range_predicate(column,**_document(v)) for v in ranges)))

def range_require_subset(requested,allowed):
    requested=_document(requested);allowed=_document(allowed)
    overlap=range_intersection(requested,allowed)
    def normalized(row):
        if row is None:return None
        return {**row,"inclusive_lower":row["inclusive_lower"] if row["lower"] is not None else True,
                "inclusive_upper":row["inclusive_upper"] if row["upper"] is not None else True}
    if normalized(overlap)!=normalized(requested):raise PermissionError("Range exceeds allowed bounds")
    return requested

def range_complement_filter(statement,column,bounds,*,include_null=False):
    """Select values outside an admitted interval with explicit NULL policy."""
    from sqlalchemy import or_
    if type(include_null) is not bool:raise ValueError("Invalid null policy")
    b=_document(bounds);conditions=[]
    if b["lower"] is not None:conditions.append(column<b["lower"] if b["inclusive_lower"] else column<=b["lower"])
    if b["upper"] is not None:conditions.append(column>b["upper"] if b["inclusive_upper"] else column>=b["upper"])
    if include_null:conditions.append(column.is_(None))
    return statement.where(or_(*conditions))
