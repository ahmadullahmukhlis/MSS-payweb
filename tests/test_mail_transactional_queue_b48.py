import pytest
from pyweb.mail_transactional_queue import QueuedMail
class Q:
    def register(self,n,h):self.handler=h
    def dispatch(self,n,p,**kw):return n,p,kw
class M:
    def send(self,*args):return args
def mail():return QueuedMail(Q(),M())
A=('a@example.test','b@example.test','hello','body')

def test_dispatch():
    assert mail().send(*A)[0]=='mail.deliver'

def test_delivery():
    assert mail().deliver(dict(zip(('sender','recipient','subject','body'),A)))==A

def test_session():
    s=object();assert mail().send(*A,session=s)[2]['session'] is s

def test_delay():
    assert mail().send(*A,delay=5)[2]['delay']==5

def test_invalid_delay():
    with pytest.raises(ValueError):mail().send(*A,delay=True)

def test_invalid_address():
    with pytest.raises(ValueError):mail().send('bad',*A[1:])

def test_header_control():
    with pytest.raises(ValueError):mail().send(*A[:2],'bad'+chr(127),'body')

def test_body_budget():
    with pytest.raises(ValueError):mail().send(*A[:3],'é'*131073)

def test_missing_field():
    with pytest.raises(ValueError):mail().deliver({'sender':'a'})

def test_invalid_delivery():
    with pytest.raises(ValueError):mail().deliver(dict(zip(('sender','recipient','subject','body'),('bad',*A[1:]))))
