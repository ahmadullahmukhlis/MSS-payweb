import pytest
from pathlib import Path
import importlib
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/mail/src"))
    return importlib.import_module("mss_pyweb_mail")
class SMTP:
    def __init__(self):self.calls=[]
    def send_message(self,message,*,to_addrs):
        self.calls.append((message,to_addrs));return {}
@pytest.fixture
def message(pkg):return pkg.Mail("sender@example.org","Subject","Body").to("user@example.org")
def test_send(pkg,message):
    smtp=SMTP();assert pkg.deliver(message,smtp)=={};assert len(smtp.calls)==1
def test_bcc(pkg,message):
    smtp=SMTP();pkg.deliver(message.bcc("hidden@example.org"),smtp)
    assert "hidden@example.org" in smtp.calls[0][1] and "Bcc" not in smtp.calls[0][0]
def test_dedup(pkg,message):
    smtp=SMTP();pkg.deliver(message.cc("user@example.org"),smtp,maximum_recipients=1)
    assert len(smtp.calls[0][1])==1
def test_recipient_limit(pkg,message):
    smtp=SMTP()
    with pytest.raises(ValueError):pkg.deliver(message.cc("other@example.org"),smtp,maximum_recipients=1)
    assert not smtp.calls
def test_size(pkg,message):
    smtp=SMTP()
    with pytest.raises(ValueError):pkg.deliver(message,smtp,maximum_bytes=1)
    assert not smtp.calls
def test_no_recipient(pkg):
    with pytest.raises(ValueError):pkg.deliver(pkg.Mail("sender@example.org","S"),SMTP())
def test_id(pkg,message):
    pkg.deliver(message,SMTP());assert message.message["Message-ID"]
def test_transport(pkg,message):
    with pytest.raises(TypeError):pkg.deliver(message,None)
def test_bool(pkg,message):
    with pytest.raises(ValueError):pkg.deliver(message,SMTP(),maximum_recipients=True)
def test_attachment(pkg,message):
    smtp=SMTP();pkg.deliver(message.attach("a.txt",b"hello"),smtp)
    assert len(list(smtp.calls[0][0].iter_attachments()))==1
