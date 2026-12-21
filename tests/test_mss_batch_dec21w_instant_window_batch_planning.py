from pyweb import validation_instant_window as m
from datetime import timedelta
import pytest
w=m.InstantWindow('2026-01-01T00:00:00Z','2026-01-01T01:00:00Z')
v=m.InstantWindow('2026-01-01T00:30:00Z','2026-01-01T02:00:00Z')

def test_window_empty():
    assert not m.window_empty(w)

def test_window_midpoint():
    assert m.window_midpoint(w)==v.start

def test_window_contains_window():
    assert m.window_contains_window(w,m.InstantWindow(w.start,v.start))

def test_window_union():
    assert m.window_union(w,v)[0].end==v.end

def test_window_merge_many():
    assert len(m.window_merge_many([v,w]))==1

def test_window_total_duration():
    assert m.window_total_duration([w,v])==timedelta(hours=2)

def test_window_coverage():
    assert m.window_coverage(w,[v])==0.5

def test_window_split_at():
    assert m.window_split_at(w,v.start)[1].start==v.start

def test_window_document():
    assert len(m.window_document([w,v]))==1

def test_window_batch_states():
    assert m.window_batch_states(w,[w.start,w.end])==('inside','after')
