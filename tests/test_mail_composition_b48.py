import pytest
from pyweb.mail_composition import Mail
def mail(**kw):return Mail('a@example.test','Hello',**kw)

def test_attachment_exact():
    assert mail(max_attachment_bytes=2).attach('a.txt',b'ab').preview()['attachments']==1

def test_aggregate_cap():
    m=mail(max_attachment_bytes=2);m.attach('a.txt',b'a')
    with pytest.raises(ValueError):m.attach('b.txt',b'bc')
    assert m.preview()['attachments']==1

def test_zero_budget():
    with pytest.raises(ValueError):mail(max_attachment_bytes=0).attach('a.txt',b'a')

def test_budget_type():
    with pytest.raises(ValueError):mail(max_attachment_bytes=True)

def test_invalid_media_type():
    with pytest.raises(ValueError):mail().attach('a.txt',b'a','text/plain; bad')

def test_recipient_cap():
    with pytest.raises(ValueError):mail().to(*['a@example.test']*101)

def test_bcc_cap():
    with pytest.raises(ValueError):mail().bcc(*['a@example.test']*101)

def test_priority_bool():
    with pytest.raises(ValueError):mail().priority(True)

def test_recipient_control():
    with pytest.raises(ValueError):mail().to('a@example.test'+chr(127))

def test_bcc_privacy():
    m=mail().bcc('b@example.test');assert b'Bcc:' not in m.as_bytes() and m.recipients()==['b@example.test']
