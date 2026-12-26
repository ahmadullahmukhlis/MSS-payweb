from datetime import datetime,timedelta,timezone
from pyweb.notification_read_state import ReadState,read_cohort_report

def test_cohort():
    base=datetime(2026,1,1,tzinfo=timezone.utc)
    sec=lambda n:base+timedelta(seconds=n)
    rows={"a":ReadState(sec(0),sec(2)),"b":ReadState(sec(1)),
          "c":ReadState(sec(9),sec(30)),"excluded":ReadState(sec(10))}
    result=read_cohort_report(rows,sec(0),sec(10),sec(10),target=timedelta(seconds=5))
    assert result["total"]==3 and result["read"]==1
    assert result["unread"]==("b","c") and result["overdue"]==("b",)
    assert result["median_read_seconds"]==2
    assert result["mature"]==2 and result["target_rate"]==.5
