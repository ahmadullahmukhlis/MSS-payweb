from pyweb import event_dispatch_report as m
import pytest

rows=(m.ListenerOutcome('a',True),m.ListenerOutcome('b',False,'ValueError'))

def test_outcome_by_name():
    assert m.outcome_by_name(rows)['b'].succeeded is False

def test_outcome_for():
    assert m.outcome_for(rows,'a').succeeded

def test_outcome_success_count():
    assert m.outcome_success_count(rows)==1

def test_outcome_failure_count():
    assert m.outcome_failure_count(rows)==1

def test_outcome_success_ratio():
    assert m.outcome_success_ratio(rows)==0.5

def test_outcome_require_inventory():
    assert m.outcome_require_inventory(rows,['b','a'])==rows[::-1]

def test_outcome_require_failure_budget():
    assert m.outcome_require_failure_budget(rows,1)==rows

def test_outcome_select_error():
    assert m.outcome_select_error(rows,'ValueError')==(rows[1],)

def test_outcome_pending_names():
    assert m.outcome_pending_names(rows,['a','c'])==('c',)

def test_outcome_retry_report():
    assert m.outcome_retry_report({'b':lambda x:x},1,rows)['summary']['failed']==0

def test_invalid():
    with pytest.raises(RuntimeError): m.outcome_require_failure_budget(rows,0)
    with pytest.raises(ValueError): m.outcome_by_name(rows+rows)
