from pyweb import event_idempotency_store as m
import pytest
def store():
    s=m.EventIdempotencyStore(4);s.record('a','1');return s

def test_receipt_checkpoint_digest():
    assert len(m.receipt_checkpoint_digest(store().checkpoint()))==64

def test_receipt_checkpoint_verify():
    assert m.receipt_checkpoint_verify(store().checkpoint(),m.receipt_checkpoint_digest(store().checkpoint())).contains('a','1')

def test_receipt_checkpoint_changes():
    assert m.receipt_checkpoint_changes(store().checkpoint(),m.EventIdempotencyStore(4).checkpoint())['removed']==(('a','1'),)

def test_receipt_checkpoint_require_retained():
    assert m.receipt_checkpoint_require_retained(store().checkpoint(),store().checkpoint())['removed']==()

def test_receipt_checkpoint_consumer_select():
    assert m.receipt_checkpoint_consumer_select(store().checkpoint(),'a')['entries']==[['a','1']]

def test_receipt_checkpoint_report():
    assert m.receipt_checkpoint_report(store().checkpoint())['remaining']==3

def test_receipt_checkpoint_require_capacity():
    assert m.receipt_checkpoint_require_capacity(store().checkpoint(),2).remaining()==3

def test_receipt_checkpoint_merge_verified():
    assert m.receipt_checkpoint_merge_verified(store(),store().checkpoint(),m.receipt_checkpoint_digest(store().checkpoint()))==0

def test_receipt_checkpoint_restore_verified():
    assert m.receipt_checkpoint_restore_verified(store(),store().checkpoint(),m.receipt_checkpoint_digest(store().checkpoint())).contains('a','1')

def test_receipt_checkpoint_consumer_budget():
    assert m.receipt_checkpoint_consumer_budget(store().checkpoint(),{'a':2})=={'a':1}

