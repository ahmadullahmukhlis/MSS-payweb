import pytest
from pyweb.mail_transactional_queue import QueuedMail

def test_delivery():
    class Queue:
        def register(self,name,handler):self.handler=handler
        def dispatch(self,name,payload,**kw):return self.handler(payload)
    class Mail:
        def send(self,*args):return args
    mail=QueuedMail(Queue(),Mail())
    assert mail.send("a@example.org","b@example.org","Hello","Body")==("a@example.org","b@example.org","Hello","Body")
    with pytest.raises(ValueError):mail.send("a","b","bad"+chr(10)+"header","body")
