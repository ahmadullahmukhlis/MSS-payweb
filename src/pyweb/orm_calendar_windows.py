"""Select date records by ISO week, fiscal year, quarter, trailing calendar months or anniversary. Operations return a new scoped Query and never execute it."""

from sqlalchemy import func
from .orm_tools import column

from datetime import date, timedelta
from .calendar_periods import add_months, quarter_start


def _window(query, field, start, stop):
    c = column(query.model, field)
    return query.filter(c >= start, c < stop)



def iso_week(query, field, year, week):
    start = date.fromisocalendar(year, week, 1)
    return _window(query, field, start, start + timedelta(days=7))


def fiscal_year(query, field, first_year, first_month):
    start = date(first_year, first_month, 1)
    return _window(query, field, start, start.replace(year=first_year + 1))


def quarter(query, field, day):
    start = quarter_start(day)
    return _window(query, field, start, add_months(start, 3))


def last_full_months(query, field, day, count):
    if type(count) is not int or count <= 0:
        raise ValueError("Expected positive count")
    stop = day.replace(day=1)
    return _window(query, field, add_months(stop, -count), stop)


def anniversary(query, field, day):
    c = column(query.model, field)
    return query.filter(func.extract("month", c) == day.month, func.extract("day", c) == day.day)
