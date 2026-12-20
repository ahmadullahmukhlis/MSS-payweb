from datetime import date
from pyweb.calendar_periods import quarter_ranges

def test_quarter_intersections():
    assert list(quarter_ranges(date(2026,3,30),date(2026,4,2))) == [
        (date(2026,3,30),date(2026,3,31)),(date(2026,4,1),date(2026,4,2))]
