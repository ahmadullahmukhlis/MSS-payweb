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


def _date_only(value):
    if type(value) is not date:raise TypeError("Expected calendar date")
    return value

def is_business_day(day,holidays=(),weekdays=(0,1,2,3,4)):
    _date_only(day)
    if not weekdays or any(type(i) is not int or not 0<=i<=6 for i in weekdays):raise ValueError("Invalid workweek")
    return day.weekday() in weekdays and day not in holidays

def next_business_day(day,holidays=(),weekdays=(0,1,2,3,4)):
    holidays=frozenset(holidays)
    for offset in range(1,3661):
        candidate=_date_only(day)+timedelta(days=offset)
        if is_business_day(candidate,holidays,weekdays):return candidate
    raise ValueError("No business day within budget")

def previous_business_day(day,holidays=(),weekdays=(0,1,2,3,4)):
    holidays=frozenset(holidays)
    for offset in range(1,3661):
        candidate=_date_only(day)-timedelta(days=offset)
        if is_business_day(candidate,holidays,weekdays):return candidate
    raise ValueError("No business day within budget")

def shift_business_days(day,count,holidays=(),weekdays=(0,1,2,3,4)):
    _date_only(day)
    if type(count) is not int or abs(count)>3660:raise ValueError("Invalid business-day count")
    holidays=frozenset(holidays)
    step=next_business_day if count>=0 else previous_business_day
    for _ in range(abs(count)):day=step(day,holidays,weekdays)
    return day

def business_day_count(start,end,holidays=(),weekdays=(0,1,2,3,4)):
    holidays=frozenset(holidays)
    return sum(is_business_day(d,holidays,weekdays) for d in dates_between(_date_only(start),_date_only(end)))

def fiscal_year_start(day,start_month=1):
    _date_only(day)
    if type(start_month) is not int or not 1<=start_month<=12:raise ValueError("Invalid fiscal month")
    return date(day.year-(day.month<start_month),start_month,1)

def fiscal_year_end(day,start_month=1):
    return add_months(fiscal_year_start(day,start_month),12)-timedelta(days=1)

def fiscal_quarter(day,start_month=1):
    start=fiscal_year_start(day,start_month)
    return ((day.year-start.year)*12+day.month-start.month)//3+1

def fiscal_quarter_bounds(day,start_month=1):
    start=add_months(fiscal_year_start(day,start_month),(fiscal_quarter(day,start_month)-1)*3)
    return start,add_months(start,3)-timedelta(days=1)

def month_ranges(start,end):
    _date_only(start)
    _date_only(end)
    if not 0<=(end-start).days<=3660:raise ValueError("Invalid date span")
    cursor=start
    while cursor<=end:
        last=min(month_end(cursor),end)
        yield cursor,last
        if last==end:break
        cursor=last+timedelta(days=1)


def quarter_ranges(start,end):
    """Yield inclusive calendar-quarter intersections with a bounded date span."""
    _date_only(start)
    _date_only(end)
    if not 0 <= (end-start).days <= 3660:
        raise ValueError("Invalid date span")
    cursor=start
    while cursor<=end:
        last=min(quarter_end(cursor),end)
        yield cursor,last
        if last==end:
            break
        cursor=last+timedelta(days=1)


def add_years(day, count):
    """Shift a date by years, clamping leap-day to the last valid day."""
    if type(count) is not int:
        raise TypeError("Expected integer")
    return add_months(_date_only(day), count * 12)


def is_weekend(day, weekdays=(5, 6)):
    """Test membership in a configurable weekend."""
    days = tuple(weekdays)
    if not days or any(type(value) is not int or not 0 <= value <= 6 for value in days):
        raise ValueError("Invalid weekend")
    return _date_only(day).weekday() in days


def day_of_year(day):
    return _date_only(day).timetuple().tm_yday


def days_in_month(day):
    day = _date_only(day)
    return calendar.monthrange(day.year, day.month)[1]


def days_in_year(day):
    return 366 if calendar.isleap(_date_only(day).year) else 365


def iso_week_bounds(year, week):
    """Return the Monday and Sunday of an ISO week."""
    if type(year) is not int or type(week) is not int:
        raise TypeError("Expected integer ISO year and week")
    return date.fromisocalendar(year, week, 1), date.fromisocalendar(year, week, 7)


def calendar_month_difference(start, end):
    """Return signed calendar month distance, ignoring day-of-month."""
    start, end = _date_only(start), _date_only(end)
    return (end.year - start.year) * 12 + end.month - start.month


def week_of_month(day, first_weekday=0):
    """One-based week row in a calendar with a configurable first weekday."""
    day = _date_only(day)
    if type(first_weekday) is not int or not 0 <= first_weekday <= 6:
        raise ValueError("Invalid first weekday")
    padding = (month_start(day).weekday() - first_weekday) % 7
    return (padding + day.day - 1) // 7 + 1


def week_ranges(start, end, first_weekday=0):
    """Yield inclusive intersections with calendar weeks."""
    start, end = _date_only(start), _date_only(end)
    if type(first_weekday) is not int or not 0 <= first_weekday <= 6:
        raise ValueError("Invalid first weekday")
    if not 0 <= (end - start).days <= 3660:
        raise ValueError("Invalid date span")
    cursor = start
    while cursor <= end:
        remaining = 6 - (cursor.weekday() - first_weekday) % 7
        last = cursor + timedelta(days=min(remaining, (end - cursor).days))
        yield cursor, last
        if last == end:
            break
        cursor = last + timedelta(days=1)


def year_ranges(start, end):
    """Yield inclusive intersections with calendar years."""
    start, end = _date_only(start), _date_only(end)
    if not 0 <= (end - start).days <= 3660:
        raise ValueError("Invalid date span")
    cursor = start
    while cursor <= end:
        last = min(year_end(cursor), end)
        yield cursor, last
        if last == end:
            break
        cursor = last + timedelta(days=1)

def business_dates(start,end,holidays=(),weekdays=(0,1,2,3,4)):
    days=dates_between(_date_only(start),_date_only(end))
    holidays=frozenset(holidays)
    return tuple(day for day in days if is_business_day(day,holidays,weekdays))

def business_day_on_or_after(day,holidays=(),weekdays=(0,1,2,3,4)):
    holidays=frozenset(holidays)
    return day if is_business_day(day,holidays,weekdays) else next_business_day(day,holidays,weekdays)

def business_day_on_or_before(day,holidays=(),weekdays=(0,1,2,3,4)):
    holidays=frozenset(holidays)
    return day if is_business_day(day,holidays,weekdays) else previous_business_day(day,holidays,weekdays)

def business_month_bounds(day,holidays=(),weekdays=(0,1,2,3,4)):
    rows=business_dates(month_start(_date_only(day)),month_end(day),holidays,weekdays)
    return (rows[0],rows[-1]) if rows else None

def business_quarter_count(day,holidays=(),weekdays=(0,1,2,3,4)):
    return len(business_dates(quarter_start(_date_only(day)),quarter_end(day),holidays,weekdays))

def business_due_date(day,count,holidays=(),weekdays=(0,1,2,3,4)):
    if type(count) is not int or not 0<=count<=3660:
        raise ValueError("Invalid deadline offset")
    holidays=frozenset(holidays)
    anchor=business_day_on_or_after(day,holidays,weekdays)
    return shift_business_days(anchor,count,holidays,weekdays)

def date_overlap(left_start,left_end,right_start,right_end):
    a,b,c,d=map(_date_only,(left_start,left_end,right_start,right_end))
    if a>b or c>d:
        raise ValueError("Reversed date range")
    first,last=max(a,c),min(b,d)
    return (first,last) if first<=last else None

def fiscal_month(day,start_month=1):
    start=fiscal_year_start(day,start_month)
    return calendar_month_difference(start,day)+1

def fiscal_period_key(day,start_month=1):
    start=fiscal_year_start(day,start_month)
    return (start.year,fiscal_month(day,start_month))

def nth_weekday(year,month,weekday,occurrence):
    if any(type(v) is not int for v in (year,month,weekday,occurrence)) or not 0<=weekday<=6 or not 1<=occurrence<=5:
        raise ValueError("Invalid weekday occurrence")
    first=date(year,month,1)
    number=1+(weekday-first.weekday())%7+7*(occurrence-1)
    return date(year,month,number) if number<=days_in_month(first) else None

def month_bounds(day):
    _date_only(day)
    return month_start(day),month_end(day)

def quarter_bounds(day):
    _date_only(day)
    return quarter_start(day),quarter_end(day)

def year_bounds(day):
    _date_only(day)
    return year_start(day),year_end(day)

def iso_week_key(day):
    _date_only(day)
    iso=day.isocalendar()
    return f"{iso.year:04d}-W{iso.week:02d}"

def month_key(day):
    _date_only(day)
    return f"{day.year:04d}-{day.month:02d}"

def quarter_key(day):
    _date_only(day)
    return f"{day.year:04d}-Q{(day.month-1)//3+1}"

def date_in_range(day,start,end):
    for v in (day,start,end): _date_only(v)
    if start>end: raise ValueError("Invalid date interval")
    return start<=day<=end

def inclusive_day_count(start,end):
    _date_only(start); _date_only(end)
    if start>end: raise ValueError("Invalid date interval")
    return (end-start).days+1

def subtract_date_interval(start,end,remove_start,remove_end):
    for v in (start,end,remove_start,remove_end): _date_only(v)
    if start>end or remove_start>remove_end: raise ValueError("Invalid date interval")
    if remove_end<start or remove_start>end: return ((start,end),)
    result=[]
    if start<remove_start: result.append((start,remove_start-timedelta(days=1)))
    if remove_end<end: result.append((remove_end+timedelta(days=1),end))
    return tuple(result)

def merge_date_intervals(intervals):
    if not isinstance(intervals,(list,tuple)) or len(intervals)>1000: raise ValueError("Invalid intervals")
    rows=[]
    for start,end in intervals:
        _date_only(start); _date_only(end)
        if start>end: raise ValueError("Invalid date interval")
        rows.append((start,end))
    result=[]
    for start,end in sorted(rows):
        if result and (start-result[-1][1]).days<=1: result[-1]=(result[-1][0],max(end,result[-1][1]))
        else: result.append((start,end))
    return tuple(result)
