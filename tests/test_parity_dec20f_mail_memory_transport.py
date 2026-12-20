import pytest
from email.message import EmailMessage
from pyweb.mail_memory_transport import MemoryTransport

def test_mail_drain():
    msg=EmailMessage();msg.set_content("hello")
    mailbox=MemoryTransport()
    mailbox.send(msg)
    assert len(mailbox.drain())==1
    assert len(mailbox)==0
    with pytest.raises(ValueError):MemoryTransport(max_message_bytes=1).send(msg)
