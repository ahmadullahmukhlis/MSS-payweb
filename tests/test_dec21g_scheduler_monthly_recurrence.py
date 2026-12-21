from datetime import date

from pyweb.scheduler_nth_weekday import previous_nth_weekday, monthly_weekdays, matches_nth_weekday, yearly_recurrences, recurrences_between, next_recurrences, recurrence_union, recurrence_position, is_last_weekday, recurrence_neighbors

def test_previous_nth_weekday():
    assert previous_nth_weekday(date(2026,2,1),0,1)==date(2026,1,5)


def test_monthly_weekdays():
    assert len(monthly_weekdays(2026,1,0))==4


def test_matches_nth_weekday():
    assert matches_nth_weekday(date(2026,1,5),0,1)


def test_yearly_recurrences():
    assert len(yearly_recurrences(2026,0,1))==12


def test_recurrences_between():
    assert recurrences_between(date(2026,1,1),date(2026,2,28),0,1)==(date(2026,1,5),date(2026,2,2))


def test_next_recurrences():
    assert next_recurrences(date(2026,1,5),0,1,count=1)==(date(2026,2,2),)


def test_recurrence_union():
    assert recurrence_union(date(2026,1,1),date(2026,1,31),[(0,1),(0,-1)])==(date(2026,1,5),date(2026,1,26))


def test_recurrence_position():
    assert recurrence_position(date(2026,1,26))==4


def test_is_last_weekday():
    assert is_last_weekday(date(2026,1,26))


def test_recurrence_neighbors():
    assert recurrence_neighbors(date(2026,1,5),0,1)['next']==date(2026,2,2)
