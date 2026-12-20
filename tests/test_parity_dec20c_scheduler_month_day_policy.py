from datetime import date
from pyweb.scheduler_month_day_policy import next_monthly_date

def test_next_monthly():
    assert next_monthly_date(date(2026,1,31),31)==date(2026,3,31)
    assert next_monthly_date(date(2026,1,31),31,missing="last")==date(2026,2,28)
    assert next_monthly_date(date(2026,1,31),31,inclusive=True)==date(2026,1,31)
    assert next_monthly_date(date(9999,12,31),31) is None
