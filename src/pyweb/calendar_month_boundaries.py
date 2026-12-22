from datetime import date, timedelta
from calendar import monthrange

def month_start(d):
    return d.replace(day=1)


def month_end(d):
    return d.replace(day=monthrange(d.year,d.month)[1])


def month_days(d):
    return monthrange(d.year,d.month)[1]


def next_month(d):
    return month_end(d)+timedelta(days=1)


def previous_month(d):
    return month_start(month_start(d)-timedelta(days=1))


def month_dates(d):
    return [month_start(d)+timedelta(days=i) for i in range(month_days(d))]


def month_remaining(d):
    return (month_end(d)-d).days


def month_elapsed(d):
    return d.day-1


def month_weekdays(d):
    return [day for day in month_dates(d) if day.weekday()<5]


def month_weekends(d):
    return [day for day in month_dates(d) if day.weekday()>=5]
