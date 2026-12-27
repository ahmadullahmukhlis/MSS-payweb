"""Select partition contributors by share, running concentration, dominance, remainder and peer average. Return SQLAlchemy selects. Supply a unique ordering column."""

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




def minimum_share(query, group, value, order, fraction):
    g, v, k = _base(query, group, value, order)
    total = func.sum(v).over(partition_by=g)
    return _matching(g, v, k, and_(total > 0, v >= fraction * total))


def pareto_prefix(query, group, value, order, fraction):
    g, v, k = _base(query, group, value, order)
    if not 0 < fraction <= 1:
        raise ValueError("Invalid fraction")
    prior = func.sum(v).over(partition_by=g, order_by=(v.desc(), k), rows=(None, -1))
    return _matching(g, v, k, func.coalesce(prior, 0) < fraction * func.sum(v).over(partition_by=g))


def dominates(query, group, value, order):
    g, v, k = _base(query, group, value, order)
    return _matching(g, v, k, v * 2 > func.sum(v).over(partition_by=g))


def remaining_under(query, group, value, order, limit):
    g, v, k = _base(query, group, value, order)
    tail = func.sum(v).over(partition_by=g, order_by=k, rows=(1, None))
    return _matching(g, v, k, func.coalesce(tail, 0) < limit)


def beats_peers(query, group, value, order, margin):
    g, v, k = _base(query, group, value, order)
    peers = func.count(v).over(partition_by=g) - 1
    rest = func.sum(v).over(partition_by=g) - v
    return _matching(g, v, k, and_(peers > 0, (v - margin) * peers > rest))
