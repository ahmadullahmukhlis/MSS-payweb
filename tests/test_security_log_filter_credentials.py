import logging
from pyweb.security_log_filter_credentials import CredentialFilter
def test_filter():
    record=logging.LogRecord("test",20,"",1,"Authorization: Bearer %s",("synthetic-token",),None)
    assert CredentialFilter().filter(record)
    assert record.getMessage()=="Authorization: Bearer [REDACTED]"
