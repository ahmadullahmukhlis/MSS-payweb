"""Find strict records, ties against history, largest step changes and final group records. Return SQLAlchemy selects. Supply a unique ordering column."""

from sqlalchemy import func

from sqlalchemy import select
from .orm_query_window_ranking import window_base


def _base(query, group, value, order):
    if len({group, value, order}) != 3:
        raise ValueError("Pass distinct grouping, measurement and unique order fields")
    source = window_base(query, (group, value, order), (order,), (group,))
    return source.c[group], source.c[value], source.c[order]


def _matching(group, value, order, predicate):
    ranked = select(group.label("bucket"), value.label("measurement"), order.label("position"),
                    predicate.label("matches")).subquery()
    return select(ranked.c.bucket, ranked.c.measurement, ranked.c.position).where(
        ranked.c.matches).order_by(ranked.c.position)




def new_high(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, v > func.max(v).over(partition_by=g, order_by=k, rows=(None, -1)))


def new_low(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, v < func.min(v).over(partition_by=g, order_by=k, rows=(None, -1)))


def retest_high(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, v == func.max(v).over(partition_by=g, order_by=k, rows=(None, -1)))


def large_step(query, group, value, order, minimum):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, func.abs(v - func.lag(v).over(partition_by=g, order_by=k)) >= minimum)


def last_maximum(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, func.row_number().over(partition_by=g, order_by=(v.desc(), k.desc())) == 1)
