from datetime import datetime,timedelta,timezone
import pytest
from pyweb.time_travel import Clock
@pytest.fixture
def c():return Clock(lambda:datetime(2026,12,23,10,30,45,tzinfo=timezone.utc))

def test_start_of_week(c):
    assert c.start_of_week().day==21

def test_start_of_next_week(c):
    assert c.start_of_next_week().day==28

def test_start_of_year(c):
    assert c.start_of_year().month==1

def test_start_of_next_year(c):
    assert c.start_of_next_year().year==2027

def test_start_of_quarter(c):
    assert c.start_of_quarter().month==10

def test_start_of_next_quarter(c):
    assert c.start_of_next_quarter().month==1 and c.start_of_next_quarter().year==2027

def test_start_of_minute(c):
    assert c.start_of_minute().second==0

def test_start_of_next_hour(c):
    assert c.start_of_next_hour().hour==11

def test_at_midnight(c):
    from datetime import date
    with c.at_midnight(date(2025,1,1)):assert c.now().year==2025
    assert c.now().year==2026

def test_advance_to_deadline(c):
    with c.at(c.now()):assert c.advance_to_deadline(timedelta(minutes=5)).minute==35
