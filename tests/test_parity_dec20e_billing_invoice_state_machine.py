import pytest
from pyweb.billing_invoice_state_machine import InvoiceStates

def test_invalid_batch_before_transaction():
    states=InvoiceStates(None)
    plan={"identity":"one","expected":"draft","target":"open","revision":0}
    with pytest.raises(ValueError):states.apply_batch([plan,plan])
    with pytest.raises(ValueError):states.apply_batch([{**plan,"target":"paid"}])
