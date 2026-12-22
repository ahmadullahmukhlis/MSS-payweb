from pyweb import scheduler_callback_isolation as m
import pytest
before={'outcomes':(m.Outcome('a',False,'ValueError'),m.Outcome('b',True)),'hook_failures':()}
after={'outcomes':(m.Outcome('a',True),),'hook_failures':()}

def test_callback_retry_merge():
    assert m.callback_retry_merge(before,after)['outcomes'][0].succeeded

def test_callback_retry_progress():
    assert m.callback_retry_progress(before,after)['recovered']==('a',)

def test_callback_retry_budget():
    assert m.callback_retry_budget(before,1)==('a',)

def test_callback_retry_authorized():
    assert m.callback_retry_authorized({'a':lambda:None},before,actor=1,authorize=lambda *v:True)['outcomes'][0].succeeded

def test_callback_outcome_document():
    assert m.callback_outcome_document(before)['outcomes'][0]['name']=='a'

def test_callback_outcome_restore():
    assert m.callback_outcome_restore(m.callback_outcome_document(before))==before

def test_callback_outcome_digest():
    assert len(m.callback_outcome_digest(before))==64

def test_callback_require_digest():
    assert m.callback_require_digest(before,m.callback_outcome_digest(before))==before

def test_callback_require_ratio():
    assert m.callback_require_ratio(before,.5)==before

def test_callback_retry_report():
    assert m.callback_retry_report(before,after)['count']==2
