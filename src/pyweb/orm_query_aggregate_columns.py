from sqlalchemy import func,select
from collections.abc import Mapping

def _fields(source,fields):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=50 or any(not isinstance(k,str) or k not in source.c for k in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid fields")
    return tuple(fields)

def _expressions(source,fields):
    if not isinstance(fields,Mapping) or not 1<=len(fields)<=50:raise ValueError("Invalid aggregate fields")
    result=[]
    for alias,pair in fields.items():
        if not isinstance(pair,(list,tuple)) or len(pair)!=2:raise ValueError("Invalid aggregate")
        field,op=pair
        if not isinstance(alias,str) or not 1<=len(alias)<=63 or not alias.isidentifier() or not isinstance(field,str) or field not in source.c or op not in ("sum","avg","min","max","count","count_distinct"):raise ValueError("Invalid aggregate")
        expression=func.count(source.c[field].distinct()) if op=="count_distinct" else getattr(func,op)(source.c[field])
        result.append(expression.label(alias))
    return tuple(result)
def aggregate_columns(statement, fields):
    source=statement.subquery()
    return select(*_expressions(source,fields))

def aggregate_distinct_count(statement,field):
    source=statement.subquery()
    if field not in source.c: raise ValueError("Unknown field")
    return select(func.count(func.distinct(source.c[field])).label("count"))

def aggregate_row_count(statement):
    return select(func.count().label("count")).select_from(statement.subquery())

def aggregate_grouped(statement,groups,fields):
    source=statement.subquery()
    groups=_fields(source,groups)
    if len(groups)>20 or not isinstance(fields,Mapping) or set(groups)&fields.keys():raise ValueError("Invalid group contract")
    return select(*(source.c[g] for g in groups),*_expressions(source,fields)).group_by(*(source.c[g] for g in groups))

def aggregate_grouped_rows(session,statement,groups,fields,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid row budget")
    result=session.execute(aggregate_grouped(statement,groups,fields).limit(maximum+1)).mappings()
    try:
        rows=result.all()
        if len(rows)>maximum: raise ValueError("Group budget exceeded")
        return [dict(r) for r in rows]
    finally: result.close()

def aggregate_summary(session,statement,fields):
    result=session.execute(aggregate_columns(statement,fields))
    try:return dict(result.mappings().one())
    finally:result.close()

def aggregate_null_counts(statement,fields):
    source=statement.subquery()
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=50 or len(set(fields))!=len(fields) or any(k not in source.c for k in fields): raise ValueError("Invalid fields")
    return select(*[(func.count()-func.count(source.c[k])).label(k) for k in fields])

def aggregate_group_counts(statement,fields):
    source=statement.subquery()
    if not isinstance(fields,(list,tuple)) or not fields or len(fields)>20 or len(set(fields))!=len(fields) or "count" in fields or any(k not in source.c for k in fields): raise ValueError("Invalid group fields")
    return select(*(source.c[k] for k in fields),func.count().label("count")).group_by(*(source.c[k] for k in fields))

def aggregate_minmax(statement,field):
    return aggregate_columns(statement,{"minimum":(field,"min"),"maximum":(field,"max")})

def aggregate_nonnull_fraction(session,statement,field):
    source=statement.subquery()
    if field not in source.c: raise ValueError("Unknown field")
    result=session.execute(select(func.count(source.c[field]),func.count()).select_from(source))
    try:a,b=result.one()
    finally:result.close()
    return a/b if b else None

def aggregate_group_threshold(statement,groups,fields,alias,minimum):
    grouped=aggregate_grouped(statement,groups,fields).subquery()
    if alias not in fields: raise ValueError("Unknown aggregate alias")
    return select(grouped).where(grouped.c[alias]>=minimum)


def aggregate_group_page(session, statement, groups, fields, *, order=(), bounds=None,
                         page=1, per_page=50, nulls="last"):
    """Return a deterministic, bounded page of grouped SQL aggregates.

    Order accepts (column_alias, "asc" | "desc") pairs. Bounds maps
    aggregate aliases to inclusive (minimum, maximum) pairs; None omits
    either limit. Group keys break ties, including NULL keys.
    """
    from sqlalchemy import case

    if type(page) is not int or page < 1 or type(per_page) is not int or not 1 <= per_page <= 1000:
        raise ValueError("Invalid aggregate page")
    offset = (page - 1) * per_page
    if offset > 1_000_000:
        raise ValueError("Aggregate page offset exceeds budget")
    if nulls not in ("first", "last"):
        raise ValueError("Invalid NULL ordering")
    source = aggregate_grouped(statement, groups, fields).subquery()
    filtered = select(source)
    if bounds is not None:
        if not isinstance(bounds, dict) or set(bounds) - set(fields):
            raise ValueError("Unknown aggregate bound")
        for alias, pair in bounds.items():
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("Expected inclusive bound pair")
            lower, upper = pair
            if lower is not None and upper is not None and lower > upper:
                raise ValueError("Inverted aggregate bounds")
            if lower is not None:
                filtered = filtered.where(source.c[alias] >= lower)
            if upper is not None:
                filtered = filtered.where(source.c[alias] <= upper)
    if not isinstance(order, (list, tuple)) or len(order) > len(source.c):
        raise ValueError("Invalid aggregate order")
    ordering = []
    seen = set()
    for pair in order:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Invalid aggregate order entry")
        alias, direction = pair
        if not isinstance(alias, str) or alias not in source.c or alias in seen or direction not in ("asc", "desc"):
            raise ValueError("Invalid aggregate order entry")
        seen.add(alias)
        ordering.append((alias, direction))
    ordering.extend((group, "asc") for group in groups if group not in seen)
    total_result = session.execute(select(func.count()).select_from(filtered.subquery()))
    try:
        total = total_result.scalar_one()
    finally:
        total_result.close()
    expressions = []
    for alias, direction in ordering:
        column = source.c[alias]
        # CASE works on engines without NULLS FIRST/LAST support.
        expressions.append(case((column.is_(None), 0 if nulls == "first" else 1),
                                else_=1 if nulls == "first" else 0).asc())
        expressions.append(column.asc() if direction == "asc" else column.desc())
    result = session.execute(filtered.order_by(*expressions).offset(offset).limit(per_page)).mappings()
    try:
        rows = [dict(row) for row in result]
    finally:
        result.close()
    return {
        "data": rows, "total": total, "page": page, "per_page": per_page,
        "last_page": max(1, (total + per_page - 1) // per_page),
        "has_previous": page > 1, "has_next": offset + per_page < total,
    }

def aggregate_weighted_average(statement,value,weight,*,alias="weighted_average",nonnegative=True):
    """Use SQL weighted sums, excluding NULL pairs and returning NULL for zero total weight."""
    from sqlalchemy import case
    source=statement.subquery()
    if not isinstance(value,str) or not isinstance(weight,str) or value not in source.c or weight not in source.c or not isinstance(alias,str) or not alias.isidentifier() or len(alias)>63 or type(nonnegative) is not bool:raise ValueError("Invalid weighted average")
    v,w=source.c[value],source.c[weight]
    valid=v.is_not(None)&w.is_not(None)
    if nonnegative:valid=valid&(w>=0)
    numerator=func.sum(case((valid,v*w),else_=None))
    denominator=func.sum(case((valid,w),else_=None))
    return select((numerator/func.nullif(denominator,0)).label(alias)).select_from(source)

def aggregate_grouped_authorized(session,statement,groups,fields,*,actor,authorize,**options):
    from .orm_tools import sync_call
    source=statement.subquery();groups=_fields(source,groups)
    _expressions(source,fields);fields={k:tuple(v) for k,v in fields.items()}
    selected=tuple(dict.fromkeys((*groups,*(v[0] for v in fields.values()))))
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in selected):raise PermissionError("Aggregate denied")
    return aggregate_grouped_rows(session,statement,groups,fields,**options)
