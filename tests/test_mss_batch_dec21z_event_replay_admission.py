from pyweb import event_envelope_codec as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
a=m.EventEnvelope.build('created',{'id':1},now=now)
b=m.EventEnvelope.build('updated',{'id':1},now=now+timedelta(seconds=1))
rows=[a,b]

def test_envelope_require_unique():
    assert m.envelope_require_unique(rows)==tuple(rows)

def test_envelope_require_names():
    assert m.envelope_require_names(rows,['created','updated'])==tuple(rows)

def test_envelope_require_time():
    assert m.envelope_require_time(rows,start=now,end=now+timedelta(seconds=2))==tuple(rows)

def test_envelope_require_budget():
    assert m.envelope_require_budget(rows,max_payload_bytes=100)==tuple(rows)

def test_envelope_changes():
    assert m.envelope_changes(rows,rows[:1])['removed']==(b.event_id,)

def test_envelope_require_append_only():
    assert m.envelope_require_append_only(rows[:1],rows)['added']==(b.event_id,)

def test_envelope_replay_plan():
    assert m.envelope_replay_plan(rows[::-1],names=['created','updated'],start=now,end=now+timedelta(seconds=2),max_payload_bytes=100)==tuple(rows)

def test_envelope_replay_plan_report():
    assert m.envelope_replay_plan_report(rows,names=['created','updated'],start=now,end=now+timedelta(seconds=2),max_payload_bytes=100)['ids']==(a.event_id,b.event_id)

def test_envelope_replay_checked():
    assert m.envelope_replay_checked(rows,lambda v:v.name,actor='admin',authorize=lambda a,v:True,names=['created','updated'],start=now,end=now+timedelta(seconds=2),max_payload_bytes=100)==('created','updated')

def test_envelope_payload_sizes():
    assert m.envelope_payload_sizes(rows)[a.event_id]==8

def test_denied_replay_preflight():
    called=[]
    with pytest.raises(PermissionError): m.envelope_replay_checked(rows,called.append,actor='admin',authorize=lambda a,v:v.name=='created',names=['created','updated'],start=now,end=now+timedelta(seconds=2),max_payload_bytes=100)
    assert not called
