from pyweb import cache_generation_tracker as m
import pytest
def tracker():
    t=m.GenerationTracker();t.advance('a');return t

def test_generation_document():
    assert m.generation_document({'a':1})=={'generations':{'a':1}}

def test_generation_checkpoint_delta():
    assert m.generation_checkpoint_delta(m.generation_document({'a':1}),m.generation_document({'a':2}))=={'a':1}

def test_generation_require_monotonic():
    assert m.generation_require_monotonic(m.generation_document({'a':1}),m.generation_document({'a':2}))['generations']=={'a':2}

def test_generation_checkpoint_digest():
    assert len(m.generation_checkpoint_digest(m.generation_document({'a':1})))==64

def test_generation_merge_documents():
    assert m.generation_merge_documents(m.generation_document({'a':1}),m.generation_document({'a':2}))['generations']=={'a':2}

def test_generation_select_document():
    assert m.generation_select_document(m.generation_document({'a':1}),['b'])['generations']=={'b':0}

def test_generation_checkpoint_report():
    assert m.generation_checkpoint_report(m.generation_document({'a':1}),m.generation_document({'a':2}))['behind']==('a',)

def test_generation_compare_and_advance():
    assert m.generation_compare_and_advance(tracker(),m.generation_document({'a':1}))=={'a':2}

def test_generation_require_current():
    assert m.generation_require_current(tracker(),m.generation_document({'a':1}))['generations']=={'a':1}

def test_generation_guarded_read():
    assert m.generation_guarded_read(tracker(),['a'],lambda:7)==7

def test_stale_read():
    t=tracker()
    with pytest.raises(RuntimeError): m.generation_guarded_read(t,['a'],lambda:t.advance('a'))
