from pyweb.event_dispatch_report import ListenerOutcome
from pyweb.event_dispatch_report import validate_outcomes,successful_listeners,failed_listeners,error_counts,outcome_summary,require_success,select_outcomes,outcome_documents,retry_failed,merge_retry_outcomes

def test_validate_outcomes():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert validate_outcomes(rows)==rows

def test_successful_listeners():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert successful_listeners(rows)==('a',)

def test_failed_listeners():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert failed_listeners(rows)==('b',)

def test_error_counts():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert error_counts(rows)=={'ValueError':1}

def test_outcome_summary():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert outcome_summary(rows)['failed']==1

def test_require_success():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert require_success(rows[:1])==rows[:1]

def test_select_outcomes():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert select_outcomes(rows,['b'])==rows[1:]

def test_outcome_documents():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert outcome_documents(rows)[1]['error_type']=='ValueError'

def test_retry_failed():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert retry_failed({'b':lambda p:None},None,rows)==(ListenerOutcome('b',True),)

def test_merge_retry_outcomes():
    rows=(ListenerOutcome('a',True),ListenerOutcome('b',False,'ValueError'))
    assert merge_retry_outcomes(rows,[ListenerOutcome('b',True)])[1].succeeded
