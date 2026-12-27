"""Select cumulative budget crossings, overdrafts, recovery, drawdowns and net target attainment. Return SQLAlchemy selects. Supply a unique ordering column."""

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




def first_excess(query, group, value, order, budget):
    g, v, k = _base(query, group, value, order)
    prior = func.coalesce(func.sum(v).over(partition_by=g, order_by=k, rows=(None, -1)), 0)
    return _matching(g, v, k, and_(prior <= budget, prior + v > budget))


def overdrawn(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, func.sum(v).over(partition_by=g, order_by=k, rows=(None, 0)) < 0)


def recovered(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    prior = func.sum(v).over(partition_by=g, order_by=k, rows=(None, -1))
    return _matching(g, v, k, and_(prior < 0, prior + v >= 0))


def gross_excess(query, group, value, order, budget):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, func.sum(func.abs(v)).over(partition_by=g, order_by=k, rows=(None, 0)) > budget)


def net_target(query, group, value, order, target):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, func.sum(v).over(partition_by=g, order_by=k, rows=(None, 0)) >= target)
