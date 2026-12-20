from datetime import datetime, timezone, timedelta
from pyweb.time_window import TimeWindow
def test_window():
    a=datetime(2020,1,1,tzinfo=timezone.utc)
    w=TimeWindow(a,a+timedelta(seconds=10))
    assert w.contains(a)
    assert not w.contains(w.end)
    assert w.seconds==10
    assert w.overlaps(w)
    assert w.intersection(w)==w
