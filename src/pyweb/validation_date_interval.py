from datetime import date, datetime
def parse_date(value):
    if isinstance(value,date) and not isinstance(value,datetime): return value
    if not isinstance(value,str) or len(value)!=10: raise ValueError("Expected ISO date")
    result=date.fromisoformat(value)
    if result.isoformat()!=value: raise ValueError("Expected ISO date")
    return result

def date_in_interval(value, start=None, end=None, *, inclusive=True):
    current=parse_date(value)
    first=parse_date(start) if start is not None else None
    last=parse_date(end) if end is not None else None
    if first is not None and last is not None and first>last: raise ValueError("Reversed interval")
    return (first is None or current>first or inclusive and current==first) and (last is None or current<last or inclusive and current==last)

def date_span(start,end):
    a,b=map(parse_date,(start,end))
    if a>b: raise ValueError('Reversed interval')
    return (b-a).days

def date_count(start,end):
    return date_span(start,end)+1

def date_range(start,end,*,maximum=3660):
    from datetime import timedelta
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid range budget')
    count=date_count(start,end)
    if count>maximum: raise ValueError('Date budget exceeded')
    a=parse_date(start)
    return tuple(a+timedelta(days=i) for i in range(count))

def date_clamp(value,start,end):
    v,a,b=map(parse_date,(value,start,end));date_span(a,b)
    return min(b,max(a,v))

def date_intersection(left,right):
    if not isinstance(left,(tuple,list)) or len(left)!=2 or not isinstance(right,(tuple,list)) or len(right)!=2: raise ValueError('Invalid intervals')
    a,b=map(parse_date,left);c,d=map(parse_date,right);date_span(a,b);date_span(c,d)
    start,end=max(a,c),min(b,d)
    return (start,end) if start<=end else None

def date_overlaps(left,right):
    return date_intersection(left,right) is not None

def date_shift(start,end,days):
    from datetime import timedelta
    if type(days) is not int or abs(days)>366000: raise ValueError('Invalid shift')
    a,b=map(parse_date,(start,end));date_span(a,b)
    return a+timedelta(days=days),b+timedelta(days=days)

def weekdays_in_range(start,end,weekdays=range(5),*,maximum=3660):
    from itertools import islice
    rows=tuple(islice(weekdays,8))
    if len(rows)>7 or any(type(v) is not int or not 0<=v<=6 for v in rows): raise ValueError('Invalid weekdays')
    return tuple(d for d in date_range(start,end,maximum=maximum) if d.weekday() in rows)

def date_range_report(start,end):
    a,b=map(parse_date,(start,end))
    return {'start':a.isoformat(),'end':b.isoformat(),'days':date_count(a,b)}

def require_date_interval(value,start=None,end=None,*,inclusive=True):
    if type(inclusive) is not bool or not date_in_interval(value,start,end,inclusive=inclusive): raise ValueError('Date outside interval')
    return parse_date(value)

def checked_interval(interval):
    if not isinstance(interval,(tuple,list)) or len(interval)!=2: raise ValueError('Invalid interval')
    a,b=map(parse_date,interval);date_span(a,b)
    return a,b

def date_interval_contains(outer,inner):
    a,b=checked_interval(outer);c,d=checked_interval(inner)
    return a<=c<=d<=b

def date_interval_gap(left,right):
    a,b=checked_interval(left);c,d=checked_interval(right)
    return max(0,(max(a,c)-min(b,d)).days-1)

def date_interval_union(left,right):
    a,b=checked_interval(left);c,d=checked_interval(right)
    if date_interval_gap(left,right): return tuple(sorted(((a,b),(c,d))))
    return ((min(a,c),max(b,d)),)

def date_interval_subtract(left,right):
    from datetime import timedelta
    a,b=checked_interval(left);overlap=date_intersection(left,right)
    if overlap is None: return ((a,b),)
    c,d=overlap;result=[]
    if a<c: result.append((a,c-timedelta(days=1)))
    if d<b: result.append((d+timedelta(days=1),b))
    return tuple(result)

def date_interval_merge_many(intervals):
    if not isinstance(intervals,(list,tuple)) or len(intervals)>1000: raise ValueError('Invalid intervals')
    result=[]
    for row in sorted(map(checked_interval,intervals)):
        if result and not date_interval_gap(result[-1],row): result[-1]=date_interval_union(result[-1],row)[0]
        else: result.append(row)
    return tuple(result)

def date_interval_total_days(intervals):
    return sum(date_count(*v) for v in date_interval_merge_many(intervals))

def date_interval_exclude_dates(interval,dates,*,maximum=3660):
    if not isinstance(dates,(tuple,list)) or len(dates)>1000: raise ValueError('Invalid exclusions')
    excluded=set(map(parse_date,dates))
    return tuple(d for d in date_range(*checked_interval(interval),maximum=maximum) if d not in excluded)

def date_interval_coverage(interval,covered):
    from fractions import Fraction
    bounds=checked_interval(interval)
    rows=[v for row in date_interval_merge_many(covered) if (v:=date_intersection(bounds,row)) is not None]
    return Fraction(date_interval_total_days(rows),date_count(*bounds))

def date_interval_split(interval,day):
    from datetime import timedelta
    a,b=checked_interval(interval);d=parse_date(day)
    if not a<d<=b: raise ValueError('Split outside interval')
    return ((a,d-timedelta(days=1)),(d,b))

def date_interval_missing(interval,covered):
    rows=(checked_interval(interval),)
    for cut in date_interval_merge_many(covered): rows=tuple(piece for row in rows for piece in date_interval_subtract(row,cut))
    return rows

def date_interval_clip_many(interval,covered):
    bounds=checked_interval(interval)
    return tuple(v for row in date_interval_merge_many(covered) if (v:=date_intersection(bounds,row)) is not None)

def date_interval_require_covered(interval,covered):
    if date_interval_missing(interval,covered): raise ValueError('Coverage incomplete')
    return checked_interval(interval)

def date_interval_coverage_report(interval,covered):
    from fractions import Fraction
    rows=date_interval_clip_many(interval,covered);total=date_count(*checked_interval(interval));days=date_interval_total_days(rows)
    return {'days':total,'covered':days,'missing':total-days,'coverage':Fraction(days,total)}

def date_interval_partition(interval,*,days=7,maximum=1000):
    from datetime import timedelta
    if type(days) is not int or days<1 or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid partition')
    a,b=checked_interval(interval);count=date_count(a,b)
    if (count+days-1)//days>maximum: raise ValueError('Partition exceeds budget')
    return tuple((a+timedelta(days=i),a+timedelta(days=min(count-1,i+days-1))) for i in range(0,count,days))

def date_interval_require_disjoint(intervals):
    if not isinstance(intervals,(list,tuple)) or len(intervals)>1000: raise ValueError('Invalid inventory')
    rows=tuple(sorted(map(checked_interval,intervals)))
    if any(a[1]>=b[0] for a,b in zip(rows,rows[1:])): raise ValueError('Intervals overlap')
    return rows

def date_interval_overlap_days(left,right):
    row=date_intersection(left,right)
    return date_count(*row) if row else 0

def date_interval_coverage_delta(interval,before,after):
    a,b=(date_interval_coverage(interval,v) for v in (before,after))
    return b-a

def date_interval_require_fraction(interval,covered,minimum):
    from fractions import Fraction
    if isinstance(minimum,bool) or not isinstance(minimum,(int,float,str,Fraction)): raise ValueError('Invalid coverage threshold')
    threshold=Fraction(str(minimum))
    if not 0<=threshold<=1 or date_interval_coverage(interval,covered)<threshold: raise ValueError('Coverage below threshold')
    return date_interval_coverage(interval,covered)

def date_interval_missing_days(interval,covered,*,maximum=3660):
    rows=date_interval_missing(interval,covered)
    if type(maximum) is not int or not 1<=maximum<=10000 or date_interval_total_days(rows)>maximum: raise ValueError('Date budget exceeded')
    return tuple(d for row in rows for d in date_range(*row,maximum=maximum))
