from pyweb import event_outbox_dispatch as m
from unittest.mock import Mock
import pytest
entries=[('a',{'id':1}),('b',{'id':2})]

def test_outbox_manifest():
    assert m.outbox_manifest(entries)[0]['name']=='a'

def test_outbox_manifest_digest():
    assert len(m.outbox_manifest_digest(entries))==64

def test_outbox_manifest_verify():
    assert m.outbox_manifest_verify(entries,m.outbox_manifest_digest(entries))==tuple(entries)

def test_outbox_name_budgets():
    assert m.outbox_name_budgets(entries,{'a':1,'b':1})==tuple(entries)

def test_outbox_byte_budgets():
    assert m.outbox_byte_budgets(entries,{'a':100,'b':100})==tuple(entries)

def test_outbox_enqueue_manifest():
    assert _enqueue()==(1,2)

def test_outbox_manifest_checkpoint():
    assert len(m.outbox_manifest_checkpoint(entries)['entries'])==2

def test_outbox_manifest_restore():
    assert m.outbox_manifest_restore(m.outbox_manifest_checkpoint(entries))==tuple(entries)

def test_outbox_manifest_enqueue_checkpoint():
    assert _enqueue(True)==(1,2)

def test_outbox_manifest_report():
    assert m.outbox_manifest_report(entries)['count']==2

def _enqueue(checkpoint=False):
    box=Mock();box.enqueue.side_effect=[1,2];session=Mock();session.in_transaction.return_value=True
    if checkpoint:return m.outbox_manifest_enqueue_checkpoint(box,session,m.outbox_manifest_checkpoint(entries),actor=1,authorize=lambda *v:True)
    return m.outbox_enqueue_manifest(box,session,entries,m.outbox_manifest_digest(entries),actor=1,authorize=lambda *v:True)
