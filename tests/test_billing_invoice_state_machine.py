import pytest
from pyweb.database import Database
from pyweb.billing_invoice_state_machine import InvoiceLifecycle,InvoiceStates

def test_lifecycle():
    db=Database("sqlite://")
    InvoiceLifecycle.__table__.create(db.engine)
    states=InvoiceStates(db)
    states.create("invoice1")
    assert states.transition("invoice1","draft","open",0)
    assert not states.transition("invoice1","draft","void",0)
    assert states.transition("invoice1","open","paid",1)
    assert states.get("invoice1")==("paid",2)
    with pytest.raises(ValueError):states.transition("invoice1","paid","open",2)
