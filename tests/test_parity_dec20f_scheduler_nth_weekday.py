from datetime import date
from pyweb.scheduler_nth_weekday import next_nth_weekday

def test_next_weekday():
    assert next_nth_weekday(date(2026,1,5),0,1)==date(2026,2,2)
    assert next_nth_weekday(date(2026,1,5),0,1,inclusive=True)==date(2026,1,5)
    assert next_nth_weekday(date(9999,12,31),0,1) is None
