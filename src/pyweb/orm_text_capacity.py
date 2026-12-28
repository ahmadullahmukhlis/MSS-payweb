"""Preflight paired text columns before combining, splitting or reducing storage widths. Operations return a new scoped Query and never execute it."""

from sqlalchemy import or_, func
from .orm_tools import column




def combined_overflow(query, left, right, width, separator=" "):
    a, b = column(query.model, left), column(query.model, right)
    if type(width) is not int or width < 0:
        raise ValueError("Invalid width")
    size = func.length(func.coalesce(a, "")) + func.length(func.coalesce(b, ""))
    return query.filter(size + len(separator) > width)


def truncation_collision(query, left, right, width):
    a, b = column(query.model, left), column(query.model, right)
    if type(width) is not int or width < 1:
        raise ValueError("Invalid width")
    return query.filter(a != b, func.substr(a, 1, width) == func.substr(b, 1, width))


def fallback_overflow(query, left, right, width):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(func.length(func.coalesce(func.nullif(a, ""), b)) > width)


def trim_saves(query, left, right, width):
    a, b = column(query.model, left), column(query.model, right)
    return query.filter(func.length(a) + func.length(b) > width, func.length(func.trim(a)) + func.length(func.trim(b)) <= width)


def ambiguous_separator(query, left, right, separator):
    a, b = column(query.model, left), column(query.model, right)
    if not separator:
        raise ValueError("Empty separator")
    return query.filter(or_(a.contains(separator, autoescape=True), b.contains(separator, autoescape=True)))
