def apply_ranges(statement,columns,ranges):
    from itertools import islice
    rows=tuple(islice(ranges,51))
    if len(rows)>50: raise ValueError("Too many ranges")
    for field,lower,upper in rows:
        if field not in columns or (lower is None and upper is None): raise ValueError("Invalid range")
        if lower is not None and upper is not None and lower>upper: raise ValueError("Reversed range")
        if lower is not None: statement=statement.where(columns[field]>=lower)
        if upper is not None: statement=statement.where(columns[field]<=upper)
    return statement

def range_bounds(lower,upper,*,inclusive_lower=True,inclusive_upper=True):
    if type(inclusive_lower) is not bool or type(inclusive_upper) is not bool or lower is None and upper is None:raise ValueError("Invalid bounds")
    if lower is not None and upper is not None and (lower>upper or lower==upper and not(inclusive_lower and inclusive_upper)):raise ValueError("Empty range")
    return {"lower":lower,"upper":upper,"inclusive_lower":inclusive_lower,"inclusive_upper":inclusive_upper}

def range_predicate(column,lower,upper,**options):
    from sqlalchemy import and_
    b=range_bounds(lower,upper,**options);conditions=[]
    if lower is not None:conditions.append(column>=lower if b["inclusive_lower"] else column>lower)
    if upper is not None:conditions.append(column<=upper if b["inclusive_upper"] else column<upper)
    return and_(*conditions)

def range_filter(statement,columns,field,lower,upper,**options):
    if field not in columns:raise ValueError("Unknown range field")
    return statement.where(range_predicate(columns[field],lower,upper,**options))

def range_contract(schema):
    if not isinstance(schema,dict) or len(schema)>50 or any(not isinstance(k,str) or not k or not isinstance(v,type) for k,v in schema.items()):raise ValueError("Invalid schema")
    return dict(schema)

def range_typed_filters(statement,columns,ranges,schema):
    schema=range_contract(schema)
    if not isinstance(ranges,dict) or not ranges.keys()<=schema.keys():raise ValueError("Invalid ranges")
    for k,b in ranges.items():
        bounds=range_bounds(**b)
        if any(v is not None and type(v) is not schema[k] for v in (bounds["lower"],bounds["upper"])):raise ValueError("Range type mismatch")
        statement=range_filter(statement,columns,k,**bounds)
    return statement

def range_contains(bounds,value):
    b=range_bounds(**bounds)
    if value is None:return False
    return (b["lower"] is None or value>b["lower"] or b["inclusive_lower"] and value==b["lower"]) and (b["upper"] is None or value<b["upper"] or b["inclusive_upper"] and value==b["upper"])

def range_intersection(left,right):
    a,b=map(lambda x:range_bounds(**x),(left,right));lo=[(v["lower"],v["inclusive_lower"]) for v in (a,b) if v["lower"] is not None];hi=[(v["upper"],v["inclusive_upper"]) for v in (a,b) if v["upper"] is not None]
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
    return statement.where(or_(*(range_predicate(column,**v) for v in ranges)))

def range_require_subset(requested,allowed):
    requested=range_bounds(**requested);allowed=range_bounds(**allowed)
    overlap=range_intersection(requested,allowed)
    def normalized(row):
        if row is None:return None
        return {**row,"inclusive_lower":row["inclusive_lower"] if row["lower"] is not None else True,
                "inclusive_upper":row["inclusive_upper"] if row["upper"] is not None else True}
    if normalized(overlap)!=normalized(requested):raise PermissionError("Range exceeds allowed bounds")
    return requested
