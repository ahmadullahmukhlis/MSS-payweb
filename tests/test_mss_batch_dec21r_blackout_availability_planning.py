from pyweb import scheduler_blackout_policy as m
from datetime import datetime,timedelta,timezone
import pytest
t=datetime(2026,1,1,tzinfo=timezone.utc)
d=lambda n:timedelta(minutes=n)
rows=[(t+d(10),t+d(20)),(t+d(30),t+d(40))]

def test_blackout_contains():
    assert m.blackout_contains(t+d(10),rows) and not m.blackout_contains(t+d(20),rows)

def test_blackout_remaining():
    assert m.blackout_remaining(t+d(15),rows)==d(5)

def test_blackout_count():
    assert m.blackout_count(rows)==2

def test_blackout_previous():
    assert m.blackout_previous(t+d(25),rows)==rows[0]

def test_blackout_intersects():
    assert m.blackout_intersects(t+d(19),t+d(21),rows)

def test_blackout_fraction():
    assert m.blackout_fraction(t,t+d(50),rows)==0.4

def test_available_slots():
    assert m.available_slots(t,t+d(45),rows,duration=d(10))==((t,t+d(10)),(t+d(20),t+d(30)))

def test_first_available_slot():
    assert m.first_available_slot(t,t+d(45),rows,duration=d(5))==(t,t+d(5))

def test_require_available_slot():
    assert m.require_available_slot(t,t+d(45),rows,duration=d(5))==(t,t+d(5))

def test_blackout_split_instants():
    assert m.blackout_split_instants([t,t+d(15)],rows)=={'available':(t,),'blocked':(t+d(15),)}

def test_no_slot():
    with pytest.raises(RuntimeError): m.require_available_slot(t,t+d(45),rows,duration=d(11))
