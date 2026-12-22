from pyweb import broadcast_shared_presence as m
from unittest.mock import Mock
from contextlib import nullcontext
import pytest
def presence():
    s=Mock();s.execute.return_value.all.return_value=[('a',120),('b',130)];s.execute.return_value.rowcount=2
    db=Mock();db.transaction.side_effect=lambda:nullcontext(s)
    return m.Presence(db,lambda *v:True,clock=lambda:100)

def test_presence_connection_page():
    assert m.presence_connection_page(presence(),1,'c','s',limit=1)['next']=='a'

def test_presence_connection_validate():
    assert len(m.presence_connection_validate(m.presence_connection_page(presence(),1,'c','s'))['items'])==2

def test_presence_connection_remaining():
    assert m.presence_connection_remaining(m.presence_connection_page(presence(),1,'c','s'))=={'a':20,'b':30}

def test_presence_connection_expiring():
    assert m.presence_connection_expiring(m.presence_connection_page(presence(),1,'c','s'),within=20)==('a',)

def test_presence_connection_report():
    assert m.presence_page_connection_report(m.presence_connection_page(presence(),1,'c','s'))['minimum_ttl']==20

def test_presence_connection_require_complete():
    assert m.presence_connection_require_complete(m.presence_connection_page(presence(),1,'c','s'))['next'] is None

def test_presence_connection_changes():
    assert m.presence_page_connection_changes(m.presence_connection_page(presence(),1,'c','s'),m.presence_connection_page(presence(),1,'c','s'))['joined']==()

def test_presence_connection_selection():
    assert m.presence_page_connection_selection('c','s',['a','b'])==('a','b')

def test_presence_renew_selection():
    assert m.presence_renew_selection(presence(),1,'c','s',['a','b'])==2

def test_presence_leave_selection():
    assert m.presence_leave_selection(presence(),1,'c','s',['a','b'],confirmed=True)==2
