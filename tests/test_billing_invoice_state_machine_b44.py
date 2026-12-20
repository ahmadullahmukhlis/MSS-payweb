import pytest
from pyweb.database import Database
from pyweb.billing_invoice_state_machine import InvoiceLifecycle,InvoiceStates
@pytest.fixture
def states():
    db=Database('sqlite://');InvoiceLifecycle.__table__.create(db.engine)
    s=InvoiceStates(db);s.create('a')
    yield s
    db.engine.dispose()

def test_initial(states):
    assert states.get('a')==('draft',0)

def test_missing(states):
    assert states.get('missing') is None

def test_open(states):
    assert states.transition('a','draft','open',0)

def test_stale(states):
    states.transition('a','draft','open',0)
    assert not states.transition('a','draft','void',0)

def test_paid_terminal(states):
    states.transition('a','draft','open',0);states.transition('a','open','paid',1)
    with pytest.raises(ValueError): states.transition('a','paid','open',2)

def test_void(states):
    assert states.transition('a','draft','void',0)

def test_invalid_identity(states):
    with pytest.raises(ValueError): states.get(' ')

def test_control_identity(states):
    with pytest.raises(ValueError): states.create('a\n')

def test_revision_overflow(states):
    with pytest.raises(ValueError): states.transition('a','draft','open',2**31-1)

def test_invalid_state_type(states):
    with pytest.raises(ValueError): states.transition('a',[],'open',0)
