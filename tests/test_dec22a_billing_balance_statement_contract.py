import pytest
from pyweb.billing_balance_statement_contract import *
def row(i=1,amount=5,end=5):return {"id":str(i),"sequence":i,"amount_minor":amount,"ending_minor":end,"currency":"USD"}
def page():return statement_page(0,[row()],currency="USD")
def test_document():assert statement_entry_document(row())==row()
def test_page():assert page()["last_sequence"]==1
def test_pages():
    with pytest.raises(ValueError):statement_pages(0,[[row()],[row(1,5,10)]],currency="USD")
def test_report():assert statement_pages_report(0,[[row()],[row(2,5,10)]],currency="USD")["closing_minor"]==10
def test_fingerprint():assert len(statement_entry_fingerprint(row()))==64
def test_page_digest():assert len(statement_page_fingerprint(page()))==64
def test_require():
    with pytest.raises(ValueError):statement_require_page(page(),"0"*64)
def test_index():assert tuple(statement_movement_index([page()]))==("1",)
def test_changes():assert statement_movement_changes([page()],[])["removed"]==("1",)
def test_auth():
    with pytest.raises(PermissionError):statement_authorized_report(0,[],currency="USD",actor=None,customer="c",authorize=lambda *_:True)
