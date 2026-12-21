import pytest
from email.message import EmailMessage
from pyweb.mail_message_identifiers import *
def msg(identifier,parent=None):
    m=EmailMessage();m["Message-ID"]=identifier
    if parent:m["In-Reply-To"]=parent
    return m
A="<a@example.com>";B="<b@example.com>"
def test_reply(): assert read_reply_id(msg(B,A))==A
def test_record(): assert thread_record(msg(A))["parent"] is None
def test_index():
    with pytest.raises(ValueError):thread_index([msg(A),msg(A)])
def test_ancestors(): assert thread_ancestors(thread_index([msg(A),msg(B,A)]),B)==(A,)
def test_validate():
    with pytest.raises(ValueError):thread_validate(thread_index([msg(A,B),msg(B,A)]))
def test_roots(): assert thread_roots(thread_index([msg(A),msg(B,A)]))==(A,)
def test_orphans(): assert thread_orphans(thread_index([msg(B,A)]))==(B,)
def test_children(): assert thread_children(thread_index([msg(B,A)]),A)==(B,)
def test_depth(): assert thread_depth(thread_index([msg(A),msg(B,A)]),B)==1
def test_report(): assert thread_report([msg(A),msg(B,A)])["max_depth"]==1
