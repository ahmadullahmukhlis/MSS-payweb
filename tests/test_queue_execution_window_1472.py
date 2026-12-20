import pytest
from datetime import datetime,timezone,timedelta
from pyweb.queue_execution_window import ExecutionWindow
def test_window():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    w=ExecutionWindow(t,t+timedelta(seconds=10))
    assert w.state(t-timedelta(seconds=1))=="waiting"
    assert w.state(t)=="ready"
    assert w.state(w.deadline)=="expired"
    assert w.remaining(t)==10
    with pytest.raises(ValueError): ExecutionWindow(t,t)
