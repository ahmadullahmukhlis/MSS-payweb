from datetime import date,datetime,timedelta
import calendar
def month_start(day):return day.replace(day=1)
def month_end(day):return day.replace(day=calendar.monthrange(day.year,day.month)[1])
def quarter_start(day):return day.replace(month=((day.month-1)//3)*3+1,day=1)
def quarter_end(day):return month_end(quarter_start(day).replace(month=quarter_start(day).month+2))
def week_start(day):return day-timedelta(days=day.weekday())
def week_end(day):return week_start(day)+timedelta(days=6)
def year_start(day):return day.replace(month=1,day=1)
def year_end(day):return day.replace(month=12,day=31)
def add_months(day,count):
    if type(count) is not int:raise TypeError("Expected integer")
    year,month=divmod(day.year*12+day.month-1+count,12)
    return day.replace(year=year,month=month+1,day=min(day.day,calendar.monthrange(year,month+1)[1]))
def days_between(start,end):return (end-start).days
def dates_between(start,end):
    count=days_between(start,end)
    if not 0<=count<=3660:raise ValueError("Invalid date span")
    return [start+timedelta(days=i) for i in range(count+1)]
def business_days(start,end,holidays=()):
    excluded=set(holidays)
    return [d for d in dates_between(start,end) if d.weekday()<5 and d not in excluded]
