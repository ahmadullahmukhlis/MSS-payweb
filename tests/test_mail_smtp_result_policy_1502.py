import pytest
from pyweb.mail_smtp_result_policy import SMTPResult
def test_smtp():
    assert SMTPResult(250).accepted
    assert SMTPResult(354).category=="intermediate"
    assert SMTPResult(451).retryable
    assert SMTPResult(550).permanent_failure
    assert not SMTPResult(550).retryable
    with pytest.raises(ValueError): SMTPResult(999)
