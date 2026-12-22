from datetime import date,datetime,timezone
from pyweb import scheduler_calendar_exclusions as m
import pytest
g=m.CalendarGuard(lambda:1,weekdays=[0,1,2,3,4],excluded=[date(2026,12,21)])
start=date(2026,12,21)
end=date(2026,12,25)

def test_calendar_first_permitted():
    assert m.calendar_first_permitted(g,start,end)==date(2026,12,22)

def test_calendar_last_permitted():
    assert m.calendar_last_permitted(g,start,end)==end

def test_calendar_date_plan():
    assert len(m.calendar_date_plan(g,start,end))==5

def test_calendar_count_denied():
    assert m.calendar_count_denied(g,start,end)==1

def test_calendar_common_dates():
    assert m.calendar_common_dates([g,g],start,end)==g.permitted_dates(start,end)

def test_calendar_any_dates():
    assert m.calendar_any_dates([g],start,end)==g.permitted_dates(start,end)

def test_calendar_date_batches():
    assert len(m.calendar_date_batches(g,start,end,batch_size=2))==2

def test_calendar_require_permitted():
    assert m.calendar_require_permitted(g,end)==end

def test_calendar_plan_difference():
    assert m.calendar_plan_difference(g,g.without_exclusions([start]),start,end)['added']==(start,)

def test_calendar_plan_report():
    assert m.calendar_plan_report(g,start,end)=={'total':5,'permitted':4,'denied':1}

