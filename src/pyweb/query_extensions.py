"""Composable query extensions. Bulk operations bypass model hooks."""
from sqlalchemy import select, func, update, delete, inspect, and_, not_
from .database import SoftDeletes
from .orm_tools import column


def where_not_in(query, name, values):
    from sqlalchemy.sql import Select
    from sqlalchemy.sql.selectable import ScalarSelect
    if isinstance(values,(Select,ScalarSelect)):
        statement=values.element if isinstance(values,ScalarSelect) else values
        if len(statement.selected_columns)!=1:raise ValueError("Expected one membership column")
    elif not isinstance(values,(list,tuple)) or len(values)>1000 or any(value is None for value in values):
        raise ValueError("Invalid membership values")
    return query.filter(column(query.model, name).not_in(values))


def where_not_between(query, name, lower, upper):
    if lower is None or upper is None:raise ValueError("Invalid range")
    return query.filter(not_(column(query.model, name).between(lower, upper)))


def where_like(query, name, pattern, *, insensitive=False):
    if not isinstance(pattern,str) or type(insensitive) is not bool:
        raise ValueError("Invalid LIKE pattern or case policy")
    attr = column(query.model, name)
    return query.filter(attr.ilike(pattern) if insensitive else attr.like(pattern))


def offset(query, amount):
    if type(amount) is not int or not 0 <= amount < 2**63:
        raise ValueError("Expected nonnegative integer offset")
    return query._new(query.statement.offset(amount))


def reorder(query, name, *, descending=False):
    if type(descending) is not bool:raise ValueError("Invalid ordering direction")
    attr = column(query.model, name)
    return query._new(query.statement.order_by(None).order_by(
        attr.desc() if descending else attr.asc()))


def reorder_many(query,ordering):
    """Replace existing ordering with an explicit list of mapped column directions."""
    if not isinstance(ordering,(list,tuple)) or not 1<=len(ordering)<=16:
        raise ValueError("Invalid ordering")
    expressions=[];seen=set()
    for item in ordering:
        if not isinstance(item,(list,tuple)) or len(item)!=2:
            raise ValueError("Invalid ordering item")
        name,descending=item
        if not isinstance(name,str) or type(descending) is not bool or name in seen:
            raise ValueError("Invalid ordering column or direction")
        seen.add(name)
        attr=column(query.model,name)
        expressions.append(attr.desc() if descending else attr.asc())
    return query._new(query.statement.order_by(None).order_by(*expressions))


def first_or_fail(query):
    result = query.first()
    if result is None:
        raise LookupError("Model not found")
    return result


def _single_result_limit(statement,maximum):
    if statement._fetch_clause is not None:
        raise ValueError("FETCH clause unsupported")
    existing=statement._limit_clause
    if existing is None:return maximum
    value=getattr(existing,"value",None)
    if type(value) is not int or value<0:
        raise ValueError("Expected static query limit")
    return min(maximum,value)


def sole(query):
    if all(getattr(query.statement,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
        from sqlalchemy import inspect
        keys=tuple(inspect(query.model).primary_key)
        statement=query._select().order_by(None).with_only_columns(*keys,maintain_column_froms=True).distinct().limit(2)
        result=query.session.execute(statement)
        try:identities=result.all()
        finally:result.close()
        if len(identities)!=1:raise LookupError("Expected exactly one model")
        query=query.filter(*(key==value for key,value in zip(keys,identities[0],strict=True)))
    rows=query.limit(_single_result_limit(query.statement,2)).get()
    if len(rows) != 1:
        raise LookupError("Expected exactly one model")
    return rows[0]


def value(query, name):
    stmt = query._select().with_only_columns(column(query.model, name),maintain_column_froms=True)
    limit=_single_result_limit(stmt,1)
    if limit==0:return None
    result=query.session.execute(stmt.limit(limit))
    try:return result.scalar()
    finally:result.close()


def distinct_values(query, name):
    source=query._select().with_only_columns(column(query.model,name).label("value"),maintain_column_froms=True)
    if all(getattr(source,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
        source=source.order_by(None)
    sub=source.subquery()
    result=query.session.scalars(select(sub.c.value).distinct().order_by(sub.c.value))
    try:return list(result)
    finally:result.close()


def aggregate(query, name, operation):
    if operation not in ("sum", "avg", "min", "max", "count", "count_distinct"):
        raise ValueError("Unsupported aggregate")
    attr = column(query.model, name)
    source=query._select().with_only_columns(attr.label("metric"),maintain_column_froms=True)
    if all(getattr(source,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
        source=source.order_by(None)
    rows=source.subquery()
    if operation=="count_distinct":
        return query.session.scalar(select(func.count(rows.c.metric.distinct())))
    return query.session.scalar(select(getattr(func, operation)(rows.c.metric)))


def count_distinct_rows(query,names):
    """Count distinct selected column tuples inside the existing query scope."""
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=16 or any(not isinstance(name,str) for name in names) or len(set(names))!=len(names):
        raise ValueError("Invalid distinct columns")
    attrs=[column(query.model,name).label(f"metric_{i}") for i,name in enumerate(names)]
    source=query._select().with_only_columns(*attrs,maintain_column_froms=True)
    if all(getattr(source,key) is None for key in ("_limit_clause","_offset_clause","_fetch_clause")):
        source=source.order_by(None)
    scoped=source.subquery()
    distinct=select(*scoped.c).distinct().subquery()
    return query.session.scalar(select(func.count()).select_from(distinct))


def aggregate_or(query,name,operation,default):
    """Use the supplied fallback only when SQL aggregation returns NULL."""
    result=aggregate(query,name,operation)
    return default if result is None else result


def _mutation_predicate(query):
    mapper = inspect(query.model)
    if mapper.persist_selectable is not mapper.local_table:
        raise ValueError("Expected single-table model")
    if query.statement._limit_clause is not None or query.statement._offset_clause is not None or query.statement._fetch_clause is not None:
        raise ValueError("Bulk operations do not support pagination")
    keys = mapper.primary_key
    from sqlalchemy import tuple_, false
    if not keys:raise ValueError("Expected mapped primary key")
    # Select unique complete identities, preserving tenant and deletion scopes.
    query.session.flush()
    scoped=query._select()
    if scoped._limit_clause is not None or scoped._offset_clause is not None or scoped._fetch_clause is not None:
        raise ValueError("Bulk operations do not support pagination")
    maximum=500//len(keys)
    if not maximum:raise ValueError("Bulk operation exceeds identity parameter budget")
    result=query.session.execute(scoped.order_by(None).with_only_columns(*keys,maintain_column_froms=True).distinct().limit(maximum+1))
    try:ids=[tuple(row) for row in result]
    finally:result.close()
    if len(ids)>maximum:
        if len(keys)==1:raise ValueError("Bulk operation exceeds 500 rows")
        raise ValueError("Bulk operation exceeds identity parameter budget")
    if not ids:return false()
    return keys[0].in_([row[0] for row in ids]) if len(keys)==1 else tuple_(*keys).in_(ids)


def bulk_update(query, values, *, allowed):
    from .model_lifecycle import _allowed_fields
    allowed=_allowed_fields(allowed)
    if not isinstance(values, dict) or not values or not set(values) <= allowed:
        raise ValueError("Invalid update fields")
    mapper = inspect(query.model)
    protected = {mapper.get_property_by_column(k).key for k in mapper.primary_key}
    protected.add("deleted_at")
    if protected.intersection(values):
        raise ValueError("Protected update fields")
    for name in values:
        column(query.model, name)
    condition = _mutation_predicate(query)
    result = query.session.execute(update(query.model).where(condition).values(**values).execution_options(synchronize_session=False))
    try:
        affected=result.rowcount
    finally:
        result.close()
    query.session.expire_all()
    return affected


def bulk_delete(query, *, force=False):
    from datetime import datetime, timezone
    if type(force) is not bool:
        raise ValueError("Expected boolean force")
    condition = _mutation_predicate(query)
    if issubclass(query.model, SoftDeletes) and not force:
        stmt = update(query.model).where(condition).values(deleted_at=datetime.now(timezone.utc))
        synchronization=False
    else:
        stmt = delete(query.model).where(condition)
        synchronization="fetch"
    result = query.session.execute(stmt.execution_options(synchronize_session=synchronization))
    try:
        affected=result.rowcount
    finally:
        result.close()
    query.session.expire_all()
    return affected
