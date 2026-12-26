import pytest
from pyweb.password_recovery import smtp_delivery_from_env,account_mail_available,single_mailbox

@pytest.fixture
def mail(monkeypatch):
    for key in ("MAIL_HOST","MAIL_FROM_ADDRESS","MAIL_PORT","MAIL_ENCRYPTION","MAIL_USERNAME","MAIL_PASSWORD","PASSWORD_RESET_URL","EMAIL_VERIFICATION_URL","TEAM_INVITATION_URL","APP_ENV"):
        monkeypatch.delenv(key,raising=False)
    monkeypatch.setenv("MAIL_HOST","smtp.example.test")
    monkeypatch.setenv("MAIL_FROM_ADDRESS","service@example.test")
    monkeypatch.setenv("EMAIL_VERIFICATION_URL","https://app.example.test")
    return monkeypatch

def test_verification_only_configuration(mail):
    assert smtp_delivery_from_env() is None
    callback=smtp_delivery_from_env(purpose="account")
    assert account_mail_available(callback,"verify-email")
    assert not account_mail_available(callback,"reset-password")
    assert account_mail_available(lambda *args:None,"reset-password")
    with pytest.raises(ValueError):callback("one@example.test","reset-password","a"*43)

@pytest.mark.parametrize("key,value",[("MAIL_PORT","0"),("MAIL_PORT","65536"),("MAIL_PORT","+587"),("MAIL_HOST","bad host"),("MAIL_FROM_ADDRESS","one@example.test,two@example.test"),("EMAIL_VERIFICATION_URL","https://app.example.test:0"),("EMAIL_VERIFICATION_URL","https://app.example.test?"),("EMAIL_VERIFICATION_URL","https://app.example.test#")])
def test_invalid_configuration(mail,key,value):
    mail.setenv(key,value)
    with pytest.raises(ValueError):smtp_delivery_from_env(purpose="verify-email")

def test_invalid_delivery_input_rejected_before_smtp(mail):
    callback=smtp_delivery_from_env(purpose="verify-email")
    for email,token in (("one@example.test,two@example.test","a"*43),("one@example.test","short")):
        with pytest.raises(ValueError):callback(email,token)
    assert single_mailbox("user@example.test")=="user@example.test"
