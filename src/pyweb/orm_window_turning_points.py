"""Detect local extrema, plateau boundaries and isolated spikes within partitions. Return SQLAlchemy selects. Supply a unique ordering column."""

from sqlalchemy import and_, func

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




def peak(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, and_(v > func.lag(v).over(partition_by=g, order_by=k), v > func.lead(v).over(partition_by=g, order_by=k)))


def trough(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, and_(v < func.lag(v).over(partition_by=g, order_by=k), v < func.lead(v).over(partition_by=g, order_by=k)))


def plateau_start(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, and_(v.is_distinct_from(func.lag(v).over(partition_by=g, order_by=k)), v == func.lead(v).over(partition_by=g, order_by=k)))


def plateau_end(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, and_(v == func.lag(v).over(partition_by=g, order_by=k), v.is_distinct_from(func.lead(v).over(partition_by=g, order_by=k))))


def spike(query, group, value, order, gap):
    g, v, k = _base(query, group, value, order)
    if gap <= 0:
        raise ValueError("Expected positive gap")
    return _matching(g, v, k, and_(v - func.lag(v).over(partition_by=g, order_by=k) >= gap, v - func.lead(v).over(partition_by=g, order_by=k) >= gap))
