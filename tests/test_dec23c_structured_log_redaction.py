from pyweb.security_log_filter_credentials import *
import logging
def scope_test():
    logger=logging.Logger("test")
    with credential_filter_scope(logger): assert len(logger.filters)==1
    return not logger.filters

def test_redact_credential_text():
    assert redact_credential_text("Bearer abc")=="Bearer [REDACTED]"

def test_credential_field_name():
    assert credential_field_name("access_token")

def test_redact_log_data():
    assert redact_log_data({"password":"abc","nested":{"token":"xyz"}})=={"password":"[REDACTED]","nested":{"token":"[REDACTED]"}}

def test_redact_log_headers():
    assert redact_log_headers({"Authorization":"Bearer abc"})["Authorization"]=="[REDACTED]"

def test_safe_log_message():
    assert safe_log_message(logging.LogRecord("x",20,"",1,"Bearer %s",("abc",),None))=="Bearer [REDACTED]"

def test_structured_log_filter():
    assert structured_log_filter().filter(logging.LogRecord("x",20,"",1,"ok",(),None))

def test_install_credential_filter():
    assert isinstance(install_credential_filter(logging.Logger("test")),logging.Filter)

def test_credential_filter_scope():
    assert scope_test()

def test_safe_log_json():
    assert safe_log_json({"token":"abc"})=='{"token":"[REDACTED]"}'

def test_log_redaction_report():
    assert log_redaction_report({"token":"abc"})["changed"]
