import pytest
from pyweb import billing_meter_events as m
from types import SimpleNamespace
def page():return {"data":[{"id":"mtrusg_a","start_time":0,"end_time":60,"aggregated_value":3}],"next_after":None}
def meter():return SimpleNamespace(summaries=lambda *a,**k:page())

def test_summary_ids():
    assert m.summary_ids(page())==("mtrusg_a",)

def test_summary_total():
    assert m.summary_total(page())==3

def test_summary_bounds():
    assert m.summary_bounds(page())==(0,60)

def test_iter_summary_pages():
    assert len(list(m.iter_summary_pages(meter(),"p","c","n",start=0,end=60)))==1

def test_collect_summaries():
    assert m.collect_summaries(meter(),"p","c","n",start=0,end=60)==page()

def test_summary_report():
    assert m.summary_report(page())["total"]==3

def test_require_complete_summaries():
    with pytest.raises(ValueError):
        m.require_complete_summaries({**page(),"next_after":"mtrusg_a"})

def test_meter_summary_report():
    assert m.meter_summary_report(meter(),"p","c","n",start=0,end=60)["report"]["complete"]

def test_require_nonoverlap():
    with pytest.raises(ValueError):
        m.require_nonoverlap({"data":[*page()["data"],{"id":"b","start_time":30,"end_time":90,"aggregated_value":2}]})

def test_reconcile_summary_total():
    assert m.reconcile_summary_total(page(),4)["difference"]==-1
