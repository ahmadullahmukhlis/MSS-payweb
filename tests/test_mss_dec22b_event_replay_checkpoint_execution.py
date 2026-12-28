from pyweb import event_envelope_codec as m
import pytest
rows=[m.EventEnvelope.from_dict({'id':'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa','name':'order','occurred_at':'2026-01-01T00:00:00+00:00','payload':{'x':1}})]

def test_envelope_replay_checkpoint():
    assert m.envelope_replay_checkpoint(rows)['completed']==()

def test_envelope_replay_verify_checkpoint():
    assert m.envelope_replay_verify_checkpoint(rows,m.envelope_replay_checkpoint(rows))['completed']==()

def test_envelope_replay_pending():
    assert len(m.envelope_replay_pending(rows,m.envelope_replay_checkpoint(rows)))==1

def test_envelope_replay_acknowledge():
    assert m.envelope_replay_acknowledge(rows,m.envelope_replay_checkpoint(rows),'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')['completed']==('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',)

def test_envelope_replay_checkpoint_report():
    assert m.envelope_replay_checkpoint_report(rows,m.envelope_replay_checkpoint(rows))['pending']==1

def test_envelope_replay_require_complete():
    assert m.envelope_replay_require_complete(rows,m.envelope_replay_checkpoint(rows,['aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa']))['pending']==0

def test_envelope_replay_checkpoint_batch():
    assert len(m.envelope_replay_checkpoint_batch(rows,m.envelope_replay_checkpoint(rows)))==1

def test_envelope_replay_checkpoint_execute():
    assert m.envelope_replay_checkpoint_execute(rows,m.envelope_replay_checkpoint(rows),lambda v:None,lambda v:None)['completed']==('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',)

def test_envelope_replay_checkpoint_merge():
    assert m.envelope_replay_checkpoint_merge(rows,m.envelope_replay_checkpoint(rows),m.envelope_replay_checkpoint(rows,['aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa']))['completed']==('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',)

def test_envelope_replay_checkpoint_authorized():
    assert m.envelope_replay_checkpoint_authorized(rows,m.envelope_replay_checkpoint(rows),lambda v:None,lambda v:None,actor=1,authorize=lambda *v:True)['completed']==('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',)
