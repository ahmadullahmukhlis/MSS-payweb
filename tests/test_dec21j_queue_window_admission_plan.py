from datetime import datetime,timedelta,timezone
from pyweb.queue_execution_window import ExecutionWindow

from pyweb.queue_execution_window import window_latest_start, window_dispatch_at, window_admission, window_limit_deadline, window_intersect_many, window_admission_batch, window_ready_order, window_capacity_plan, window_retry_at, window_dispatch_callback

def test_window_latest_start():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_latest_start(w,s)==a+s


def test_window_dispatch_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_dispatch_at(w,a-s)==a


def test_window_admission():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_admission(w,a-s)['state']=='deferred'


def test_window_limit_deadline():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_limit_deadline(w,a+s).duration()==s


def test_window_intersect_many():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_intersect_many([w,w])==w


def test_window_admission_batch():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_admission_batch({'x':w},a)['x']['state']=='ready'


def test_window_ready_order():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_ready_order({'x':w},a)==('x',)


def test_window_capacity_plan():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_capacity_plan({'x':w},a,slots=0)['waiting']==('x',)


def test_window_retry_at():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_retry_at(w,a,2*s) is None


def test_window_dispatch_callback():
    a=datetime(2026,1,1,tzinfo=timezone.utc);s=timedelta(minutes=1);w=ExecutionWindow(a,a+2*s)
    assert window_dispatch_callback(w,a,lambda:1,lambda v:2)==1
