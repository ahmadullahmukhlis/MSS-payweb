from pyweb import notification_read_state as m
from datetime import datetime,timezone
from unittest.mock import Mock
from contextlib import nullcontext
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
def store():
    s=Mock();s.execute.return_value.rowcount=2;s.scalar.return_value=2
    s.scalars.return_value=iter(['a','b'])
    db=Mock();db.transaction.side_effect=lambda:nullcontext(s)
    return m.InboxReadStore(db)

def test_validate_selection():
    assert store().validate_selection('u',['a','b'])==('a','b')

def test_authorize_recipient():
    assert store().authorize_recipient('u',1,lambda *v:True)=='u'

def test_authorized_mark_many():
    assert store().authorized_mark_many('u',['a','b'],now,actor=1,authorize=lambda *v:True)==2

def test_mark_unread_many():
    assert store().mark_unread_many('u',['a','b'])==2

def test_authorized_mark_unread_many():
    assert store().authorized_mark_unread_many('u',['a','b'],actor=1,authorize=lambda *v:True)==2

def test_read_count():
    assert store().read_count('u')==2

def test_read_page():
    assert store().read_page('u',limit=1)=={'ids':('a',),'next':'a'}

def test_authorized_read_page():
    assert store().authorized_read_page('u',actor=1,authorize=lambda *v:True)['ids']==('a','b')

def test_inbox_counts():
    assert _counts()=={'unread':2,'read':1,'total':3}

def test_authorized_counts():
    assert _counts(True)['total']==3

def _counts(auth=False):
    s=Mock();s.execute.return_value.all.return_value=[(True,2),(False,1)]
    db=Mock();db.transaction.side_effect=lambda:nullcontext(s)
    q=m.InboxReadStore(db)
    return q.authorized_counts('u',actor=1,authorize=lambda *v:True) if auth else q.inbox_counts('u')
