from pyweb.calendar_month_boundaries import *

def test_month_start():
    assert month_start(date(2024,2,20)) == date(2024,2,1)


def test_month_end():
    assert month_end(date(2024,2,20)) == date(2024,2,29)


def test_month_days():
    assert month_days(date(2024,2,1)) == 29


def test_next_month():
    assert next_month(date(2024,12,1)) == date(2025,1,1)


def test_previous_month():
    assert previous_month(date(2024,1,3)) == date(2023,12,1)


def test_month_dates():
    assert month_dates(date(2024,2,1)) == [date(2024,2,i) for i in range(1,30)]


def test_month_remaining():
    assert month_remaining(date(2024,2,28)) == 1


def test_month_elapsed():
    assert month_elapsed(date(2024,2,3)) == 2


def test_month_weekdays():
    assert month_weekdays(date(2024,2,1)) == [date(2024,2,i) for i in range(1,30) if date(2024,2,i).weekday()<5]


def test_month_weekends():
    assert month_weekends(date(2024,2,1)) == [date(2024,2,i) for i in range(1,30) if date(2024,2,i).weekday()>=5]
