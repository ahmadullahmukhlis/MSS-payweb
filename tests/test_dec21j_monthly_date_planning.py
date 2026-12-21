from datetime import date

from pyweb.scheduler_month_day_policy import previous_monthly_date, monthly_dates_between, monthly_date_matches, monthly_date_sequence, yearly_monthly_dates, monthly_date_neighbors, monthly_date_union, monthly_date_delay, monthly_date_report, monthly_date_rule

def test_previous_monthly_date():
    assert previous_monthly_date(date(2026,3,1),31,missing='last')==date(2026,2,28)


def test_monthly_dates_between():
    assert monthly_dates_between(date(2026,1,1),date(2026,3,31),31)==(date(2026,1,31),date(2026,3,31))


def test_monthly_date_matches():
    assert monthly_date_matches(date(2026,2,28),31,missing='last')


def test_monthly_date_sequence():
    assert monthly_date_sequence(date(2026,1,1),31,count=2)==(date(2026,1,31),date(2026,3,31))


def test_yearly_monthly_dates():
    assert len(yearly_monthly_dates(2026,31))==7


def test_monthly_date_neighbors():
    assert monthly_date_neighbors(date(2026,1,31),31)['next']==date(2026,3,31)


def test_monthly_date_union():
    assert monthly_date_union(date(2026,2,1),date(2026,2,28),[30,31],missing='last')==(date(2026,2,28),)


def test_monthly_date_delay():
    assert monthly_date_delay(date(2026,1,30),31)==1


def test_monthly_date_report():
    assert monthly_date_report(2026,31,missing='last')['clamped'][0]==date(2026,2,28)


def test_monthly_date_rule():
    assert monthly_date_rule(31)(date(2026,1,31))
