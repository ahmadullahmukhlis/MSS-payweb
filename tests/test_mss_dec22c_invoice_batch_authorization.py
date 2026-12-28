from pyweb import billing_invoice_state_machine as m
from unittest.mock import Mock
from contextlib import contextmanager
from pyweb.database import Database
import pytest
s=m.InvoiceStates(None)
plan={'identity':'a','expected':'draft','target':'open','revision':0}

def test_invoice_batch_validate():
    assert s.invoice_batch_validate([plan])==(plan,)

def test_invoice_batch_plan():
    assert _planned()[0]['target']=='open'

def test_invoice_batch_preview():
    assert s.invoice_batch_preview([plan])[0]['revision']==1

def test_invoice_batch_authorize():
    assert s.invoice_batch_authorize([plan],actor=1,authorize=lambda *v:True)==(plan,)

def test_invoice_batch_apply_authorized():
    assert _apply()==1

def test_invoice_batch_stale():
    assert _stale()==('a',)

def test_invoice_batch_require_current():
    assert _current()==(plan,)

def test_invoice_batch_target_counts():
    assert s.invoice_batch_target_counts([plan])=={'open':1}

def test_invoice_batch_terminal_targets():
    assert s.invoice_batch_terminal_targets([plan])==()

def test_invoice_batch_report():
    assert _report()['ready']

@contextmanager
def _stored_invoice(*,opened=False):
    db=Database("sqlite://")
    m.InvoiceLifecycle.__table__.create(db.engine)
    try:
        service=m.InvoiceStates(db)
        service.create("a")
        if opened:assert service.transition("a","draft","open",0)
        yield service
    finally:db.dispose()

def _planned():
    with _stored_invoice() as q:return q.invoice_batch_plan({"a":"open"})
def _apply():
    with _stored_invoice() as q:
        result=q.invoice_batch_apply_authorized([plan],actor=1,authorize=lambda *v:True,confirmed=True)
        assert q.get("a")==("open",1)
        return result
def _stale():
    with _stored_invoice(opened=True) as q:return q.invoice_batch_stale([plan])
def _current():
    with _stored_invoice() as q:return q.invoice_batch_require_current([plan])
def _report():
    with _stored_invoice() as q:return q.invoice_batch_report([plan])
def test_denied_before_mutation():
    q=m.InvoiceStates(None);q.apply_batch=Mock()
    with pytest.raises(PermissionError):q.invoice_batch_apply_authorized([plan],actor=1,authorize=lambda *v:False,confirmed=True)
    q.apply_batch.assert_not_called()
