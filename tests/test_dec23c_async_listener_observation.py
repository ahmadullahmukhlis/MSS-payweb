from pyweb.events_listener_outcome_observer import *
import asyncio
class Bus:
    def listen(self,name,callback): self.cb=callback
ROWS=[{"event":"x","outcome":"completed","seconds":1},{"event":"x","outcome":"failed","seconds":3}]

def test_observed_callback():
    assert observed_callback("x",lambda x:x,lambda r:None)(1)==1

def test_observed_async_callback():
    assert asyncio.run(observed_async_callback("x",lambda x:x,lambda r:None)(1))==1

def test_listen_observed_async():
    assert asyncio.run(listen_observed_async(Bus(),"x",lambda x:x,lambda r:None)(1))==1

def test_outcome_percentile():
    assert outcome_percentile(ROWS,95)==3

def test_outcome_filter():
    assert len(outcome_filter(ROWS,outcome="failed"))==1

def test_outcome_failure_rate():
    assert outcome_failure_rate(ROWS)==.5

def test_outcome_latency_report():
    assert outcome_latency_report(ROWS)["p95"]==3

def test_outcome_require_slo():
    assert outcome_require_slo(ROWS,max_failure_rate=.5,max_p95=3)["count"]==2

def test_outcome_compare():
    assert outcome_compare(ROWS,ROWS)["failure_change"]==0

def test_outcome_event_latency():
    assert outcome_event_latency(ROWS)["x"]["maximum"]==3
