from pyweb.billing_invoice_state_machine import InvoiceStates
import pytest
s=InvoiceStates(None)

def test_invoice_transition_edges():
    assert ('draft','open') in s.invoice_transition_edges()

def test_invoice_terminal_states():
    assert s.invoice_terminal_states()==('paid','void')

def test_invoice_predecessors():
    assert s.invoice_predecessors('open')==('draft',)

def test_invoice_reachable_states():
    assert s.invoice_reachable_states('draft')==('open','paid','uncollectible','void')

def test_invoice_transition_path():
    assert s.invoice_transition_path('draft','paid')==('draft','open','paid')

def test_invoice_transition_distance():
    assert s.invoice_transition_distance('draft','paid')==2

def test_invoice_validate_path():
    assert s.invoice_validate_path(['draft','open','paid'])==('draft','open','paid')

def test_invoice_graph_report():
    assert len(s.invoice_graph_report()['states'])==5

def test_invoice_validate_plan():
    assert s.invoice_validate_plan({'identity':'i','expected':'draft','target':'open','revision':0})['target']=='open'

def test_invoice_plan_preview():
    assert s.invoice_plan_preview({'identity':'i','expected':'open','target':'paid','revision':1})['terminal']
