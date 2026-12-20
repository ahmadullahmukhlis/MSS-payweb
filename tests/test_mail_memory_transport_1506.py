import pytest
from email.message import EmailMessage
from pyweb.mail_memory_transport import MemoryTransport
def test_transport():
    t=MemoryTransport(1)
    m=EmailMessage()
    m["Subject"]="original"
    m.set_content("body")
    t.send(m)
    m.replace_header("Subject","changed")
    assert len(t)==1
    assert t.messages()[0]["Subject"]=="original"
    assert t.messages()[0].get_content().strip()=="body"
    with pytest.raises(OverflowError): t.send(m)
    t.clear()
    assert t.messages()==()
