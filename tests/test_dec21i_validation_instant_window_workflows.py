from datetime import datetime,timedelta,timezone
from pyweb.validation_instant_window import InstantWindow
from pyweb.validation_instant_window import window_seconds, window_contains_all, window_select, window_partition, window_state, window_require, window_progress, window_intersection_many, window_gap, window_rule

def test_window_seconds():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_seconds(w)==3600


def test_window_contains_all():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_contains_all(w,[a])


def test_window_select():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_select(w,[a,b])==(a,)


def test_window_partition():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert len(window_partition(w,1800))==2


def test_window_state():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_state(w,b)=='after'


def test_window_require():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_require(w,a)==a


def test_window_progress():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_progress(w,a+timedelta(minutes=30))==.5


def test_window_intersection_many():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_intersection_many([w,w]).as_dict()==w.as_dict()


def test_window_gap():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_gap(w,w.shift(timedelta(hours=2)))==timedelta(hours=1)


def test_window_rule():
    a=datetime(2026,1,1,tzinfo=timezone.utc);b=a+timedelta(hours=1);w=InstantWindow(a,b)
    assert window_rule(w)(a)
