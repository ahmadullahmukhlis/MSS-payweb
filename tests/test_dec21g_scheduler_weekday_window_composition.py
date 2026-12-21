from datetime import time,datetime,timezone
from pyweb.scheduler_weekday_windows import WeekdayWindow

from pyweb.scheduler_weekday_windows import weekday_window, window_weekdays, window_seconds, window_weekly_seconds, window_in_zone, any_window, all_windows, restrict_weekdays, window_description, window_from_description

def test_weekday_window():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert weekday_window([0],time(22),time(2)).overnight


def test_window_weekdays():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert window_weekdays(w)==(0,)


def test_window_seconds():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert window_seconds(w)==14400


def test_window_weekly_seconds():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert window_weekly_seconds(w)==14400


def test_window_in_zone():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert window_in_zone(w,datetime(2026,1,5,23,tzinfo=timezone.utc),'UTC')


def test_any_window():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert any_window([w],datetime(2026,1,6,1,tzinfo=timezone.utc))


def test_all_windows():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert not all_windows([w],datetime(2026,1,6,3,tzinfo=timezone.utc))


def test_restrict_weekdays():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert restrict_weekdays(w,[1]) is None


def test_window_description():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert window_description(w)['start']=='22:00:00'


def test_window_from_description():
    w=WeekdayWindow(frozenset({0}),time(22),time(2),True)
    assert window_from_description(window_description(w))==w
