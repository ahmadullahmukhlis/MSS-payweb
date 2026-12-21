from pyweb import mail_smtp_result_policy as m
import pytest
rows={'a@example.org':250,'b@example.org':450,'c@example.org':550,'d@example.org':354}

def test_smtp_accepted_recipients():
    assert m.smtp_accepted_recipients(rows)==('a@example.org',)

def test_smtp_retry_recipients():
    assert m.smtp_retry_recipients(rows)==('b@example.org',)

def test_smtp_failed_recipients():
    assert m.smtp_failed_recipients(rows)==('c@example.org',)

def test_smtp_pending_recipients():
    assert m.smtp_pending_recipients(rows)==('d@example.org',)

def test_smtp_accepted_ratio():
    assert m.smtp_accepted_ratio(rows)==0.25

def test_smtp_select_responses():
    assert m.smtp_select_responses(rows,['a@example.org'])=={'a@example.org':250}

def test_smtp_retry_responses():
    assert m.smtp_retry_responses(rows)=={'b@example.org':450}

def test_smtp_require_final():
    assert m.smtp_require_final({'a@example.org':250})=={'a@example.org':250}

def test_smtp_retry_merge_report():
    assert m.smtp_retry_merge_report(rows,{'b@example.org':250})['report']['counts']['accepted']==2

def test_smtp_failure_budget():
    assert m.smtp_failure_budget(rows,1)==rows

def test_reject_intermediate():
    with pytest.raises(ValueError): m.smtp_require_final(rows)
