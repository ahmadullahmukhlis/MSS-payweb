"""Evaluate on-hand and reserved unit columns for allocation, shortfalls, safety stock, utilization and replenishment. Operations return a new scoped Query and never execute it."""

from .orm_tools import column




def can_reserve(query, left, right, units, floor=0):
    a, b = column(query.model, left), column(query.model, right)
    if type(units) is not int or units < 1 or floor < 0:
        raise ValueError("Invalid reservation")
    return query.filter(b >= 0, a - b >= units + floor)


def overcommitted(query, left, right):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(a >= 0, b > a)


def below_floor(query, left, right, floor):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(b >= 0, a >= b, a - b < floor)


def busy(query, left, right, fraction):
    a, b = column(query.model, left), column(query.model, right)
    if not 0 <= fraction <= 1:
        raise ValueError("Invalid utilization")
    return query.filter(a > 0, b <= a, b >= a * fraction)


def needs_pack(query, left, right, target, pack_size):
    a, b = column(query.model, left), column(query.model, right)
    if target < 0 or pack_size <= 0:
        raise ValueError("Invalid restocking policy")
    return query.filter(a >= 0, b >= 0, target - (a - b) >= pack_size)
