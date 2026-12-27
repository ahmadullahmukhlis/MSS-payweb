"""Explicit, scoped query selection helpers."""
from datetime import date, datetime, timedelta
from sqlalchemy import select, func, inspect, and_, or_, not_, tuple_
from .database import Query
from .orm_tools import column, predicate, sync_call


def when(query, condition, callback, otherwise=None):
    fn = callback if condition else otherwise
    if fn is None:
        return query
    result = sync_call(fn, query)
    if not isinstance(result, Query) or result.model is not query.model or result.session is not query.session:
        raise TypeError("Callback must return a query for the same model and session")
    return result


def unless(query, condition, callback, otherwise=None):
    return when(query, not condition, callback, otherwise)


def where_all(query, *expressions):
    if not expressions:
        raise ValueError("Expected predicates")
    return query.filter(and_(*(predicate(e) for e in expressions)))


def where_none(query, *expressions):
    if not expressions:
        raise ValueError("Expected predicates")
    return query.filter(not_(or_(*(predicate(e) for e in expressions))))


def where_column(query, left, comparison, right):
    import operator
    operations = {"=": operator.eq, "==":operator.eq, "!=": operator.ne, "<>":operator.ne, ">": operator.gt,
                  ">=": operator.ge, "<": operator.lt, "<=": operator.le}
    if not isinstance(comparison,str) or comparison not in operations:
        raise ValueError("Invalid comparison")
    return query.filter(operations[comparison](column(query.model, left), column(query.model, right)))


def where_date(query, name, day):
    if not isinstance(day, date) or isinstance(day, datetime):
        raise TypeError("Expected calendar date")
    from sqlalchemy import Date, DateTime
    attr = column(query.model, name)
    if isinstance(attr.type, DateTime):
        start=datetime.combine(day,datetime.min.time())
        if day==date.max:
            return query.filter(attr>=start,attr<=datetime.max)
        return query.filter(attr>=start,attr<datetime.combine(day+timedelta(days=1),datetime.min.time()))
    if isinstance(attr.type, Date):
        return query.filter(attr == day)
    raise TypeError("Expected date or datetime column")


def where_year(query, name, year):
    if type(year) is not int or not 1 <= year <= 9999:
        raise ValueError("Invalid year")
    from sqlalchemy import Date, DateTime
    attr = column(query.model, name)
    if isinstance(attr.type, DateTime):
        if year==9999:return query.filter(attr>=datetime(year,1,1),attr<=datetime.max)
        return query.filter(attr >= datetime(year, 1, 1), attr < datetime(year + 1, 1, 1))
    if isinstance(attr.type, Date):
        if year==9999:return query.filter(attr>=date(year,1,1),attr<=date.max)
        return query.filter(attr >= date(year, 1, 1), attr < date(year + 1, 1, 1))
    raise TypeError("Expected date or datetime column")


def latest(query, name="created_at"):
    return query.reorder(name, descending=True)


def oldest(query, name="created_at"):
    return query.reorder(name)


def doesnt_exist(query):
    return not query.exists()


def find_many(query, identities):
    mapper = inspect(query.model)
    if not isinstance(identities, (list, tuple)) or len(identities) > 500:
        raise ValueError("Expected up to 500 identities")
    keys = [mapper.get_property_by_column(pk).key for pk in mapper.primary_key]
    if len(keys) == 1:
        return query.where_in(keys[0], identities).get()
    if len(identities) * len(keys) > 500:
        raise ValueError("Composite identity parameter budget exceeded")
    if any(not isinstance(identity, (list, tuple)) or len(identity) != len(keys)
           or any(value is None for value in identity) for identity in identities):
        raise ValueError("Invalid composite identity")
    attrs = [column(query.model, key) for key in keys]
    return query.filter(tuple_(*attrs).in_([tuple(identity) for identity in identities])).get()


def simple_page(query, page=1, per_page=20):
    if type(page) is not int or type(per_page) is not int or page < 1 or not 1 <= per_page <= 100:
        raise ValueError("Invalid pagination")
    if not query.statement._order_by_clauses:
        raise ValueError("Simple pagination requires explicit ordering")
    if query.statement._limit_clause is not None or query.statement._offset_clause is not None or query.statement._fetch_clause is not None:
        raise ValueError("Expected unpaginated query")
    offset=(page-1)*per_page
    if offset>=2**63:raise ValueError("Pagination offset exceeds database range")
    stable=query._new(query.statement.order_by(*inspect(query.model).primary_key))
    rows = stable.offset(offset).limit(per_page + 1).get()
    return {"data": rows[:per_page], "page": page, "per_page": per_page,
            "has_more": len(rows) > per_page}
