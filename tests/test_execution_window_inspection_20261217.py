import pytest
from pyweb import scheduler_timezone_window as m
from datetime import datetime,time,timezone
def window():return m.ExecutionWindow("UTC",time(9),time(17),weekdays=[0])
def instant(hour):return datetime(2026,12,14,hour,tzinfo=timezone.utc)

def test_local_instant():
    assert window().local_instant(instant(9)).hour==9

def test_crosses_midnight():
    assert not window().crosses_midnight()

def test_active_weekdays():
    assert window().active_weekdays()==(0,)

def test_nominal_duration_seconds():
    assert window().nominal_duration_seconds()==28800

def test_opening_weekday():
    assert window().opening_weekday(instant(10))==0

def test_filter_instants():
    assert window().filter_instants([instant(8),instant(9)])==(instant(9),)

def test_first_allowed():
    assert window().first_allowed([instant(8),instant(10)])==instant(10)

def test_window_report():
    assert window().window_report(instant(17))["allowed"] is False

def test_with_weekdays():
    assert not window().with_weekdays([1]).allows(instant(10))

def test_with_hours():
    assert window().with_hours(time(8),time(9)).allows(instant(8))
