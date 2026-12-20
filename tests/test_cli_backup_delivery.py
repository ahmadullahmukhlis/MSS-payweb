import pytest
from pyweb import cli_backup_delivery as delivery

ALERTS=[{"severity":"warning","code":"backup_missing","message":"No backup"}]

def test_retry(monkeypatch):
    calls=[]
    def send(alerts):
        calls.append(alerts)
        if len(calls)==1:raise OSError("secret")
    monkeypatch.setattr(delivery,"webhook_sender",lambda env:send)
    result=delivery.deliver_alerts(ALERTS,["webhook"],env={},sleep=lambda _:None)
    assert result==[{"channel":"webhook","status":"delivered","attempts":2}]

def test_permanent_failure(monkeypatch):
    def send(alerts):raise ValueError("secret")
    monkeypatch.setattr(delivery,"email_sender",lambda env:send)
    result=delivery.deliver_alerts(ALERTS,["email"],env={},sleep=lambda _:None)
    assert result==[{"channel":"email","status":"failed","attempts":1}]

def test_no_alerts():
    assert delivery.deliver_alerts([],["email"],env={})==[]

@pytest.mark.parametrize("url",["http://example.org","https://user:pass@example.org","https://example.org/#fragment"])
def test_invalid_webhook(url):
    with pytest.raises(ValueError):delivery.webhook_sender({"PYWEB_BACKUP_WEBHOOK_URL":url})

def test_missing_smtp():
    with pytest.raises(ValueError):delivery.email_sender({})

def test_no_redirect():
    assert delivery.NoRedirect().redirect_request(None,None,302,"",{}, "https://other.example")==None

def test_channel_deduplication(monkeypatch):
    sent=[]
    monkeypatch.setattr(delivery,"email_sender",lambda env:sent.append)
    result=delivery.deliver_alerts(ALERTS,["email","email"],env={})
    assert len(sent)==len(result)==1
