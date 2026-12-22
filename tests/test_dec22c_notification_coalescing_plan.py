import pytest
from datetime import datetime,timezone,timedelta
from pyweb.notification_coalescing_plan import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
R=[{"recipient":"u","topic":"a","created_at":T+timedelta(seconds=i),"v":i} for i in (0,30,60)]
def test_seconds():
    with pytest.raises(ValueError):coalescing_window_seconds(0)
def test_inventory():assert len(coalescing_timed_inventory(R))==3
def test_groups():assert coalescing_window_groups(R)[0][1]==(0,1)
def test_plan():assert coalescing_window_plan(R)[0]["record"]["v"]==30
def test_report():assert coalescing_window_report(R)["saved"]==1
def test_due():assert len(coalescing_window_due(R,T+timedelta(seconds=60)))==1
def test_waiting():assert len(coalescing_window_waiting(R,T+timedelta(seconds=60)))==1
def test_deadline():assert coalescing_window_deadline(coalescing_window_plan(R)[0],60)==T+timedelta(seconds=60)
def test_dispatch():assert coalescing_window_dispatch(R,T+timedelta(seconds=60),lambda r:r["v"],authorize=lambda *_:True)==(30,)
def test_next():assert coalescing_window_next(R,T)==T+timedelta(seconds=60)
