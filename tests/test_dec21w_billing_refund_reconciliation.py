import pytest
from pyweb.billing_refund_reconciliation import *
def row(state="pending",key="a",amount=20):return {"id":key,"amount_minor":amount,"state":state}
def test_index():assert refund_index([row()])["a"]==row()
def test_transition():
    assert refund_transition(row(),row("succeeded"))["state"]=="succeeded"
    with pytest.raises(ValueError):refund_transition(row("succeeded"),row())
def test_snapshot():
    with pytest.raises(ValueError):reconcile_refund_snapshot([row()],[])
def test_gate():
    with pytest.raises(ValueError):refund_snapshot_gate(10,[],[row()])
def test_terminal():assert refund_terminal_inventory([row("failed")])==("a",)
def test_movements():assert refund_settlement_movements([row()],[row("succeeded")])==({"id":"a","amount_minor":20},)
def test_plan():assert refund_reservation_plan(50,[row()],[row(key="b")])["balance"]["available_minor"]==10
def test_digest():assert refund_snapshot_digest([row(),row(key="b")])==refund_snapshot_digest([row(key="b"),row()])
def test_require():
    with pytest.raises(ValueError):refund_require_snapshot([row()],"0"*64)
def test_report():assert refund_reconciliation_report(50,[row()],[row("succeeded")])["balance"]["refunded_minor"]==20
