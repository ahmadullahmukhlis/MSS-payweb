import pytest
from pyweb.queue_handler_latency_metrics import instrument
def test_metrics():
    records=[]
    def fail(p):raise ValueError("example")
    with pytest.raises(ValueError):instrument(fail,records.append,name="mail",clock=lambda:1)({})
    assert records==[{"handler":"mail","outcome":"failed","seconds":0}]
