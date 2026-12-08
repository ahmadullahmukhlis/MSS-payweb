from datetime import datetime,timezone
from pyweb.scheduler_clock_window_policy import within_window,windowed_task
def test_window():
    now=datetime(2026,1,1,23,tzinfo=timezone.utc)
    assert within_window(now,start_hour=22,end_hour=6)
    assert not within_window(now,start_hour=8,end_hour=18)
    assert windowed_task(lambda:7,start_hour=22,end_hour=6,clock=lambda:now)()==7
