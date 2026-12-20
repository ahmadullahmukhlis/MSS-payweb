import pytest
from pyweb import billing_saved_cards as m
from types import SimpleNamespace
def card(identity="pm_a",month=6,year=2027):
    return {"id":identity,"brand":"visa","last4":"1234","exp_month":month,"exp_year":year}
def service():return SimpleNamespace(cards=lambda *a,**k:{"data":[card()],"next_after":None})

def test_validate_month():
    with pytest.raises(ValueError):m.validate_month(2027,True)

def test_card_metadata():
    assert m.card_metadata({**card(),"secret":"x"})==card()

def test_months_remaining():
    assert m.months_remaining(card(),year=2027,month=5)==1

def test_expiry_status():
    assert m.expiry_status(card(),year=2027,month=6)=="expiring"

def test_expiry_metadata():
    assert "last4" not in m.expiry_metadata(card(),year=2027,month=6)

def test_validate_card_page():
    assert m.validate_card_page({"data":[card()],"next_after":None})["data"]==(card(),)

def test_collect_card_metadata():
    assert m.collect_card_metadata(service(),1,"cus_a")["next_after"] is None

def test_expiry_report():
    assert m.expiry_report([card()],year=2027,month=7)["statuses"]=={"expired":1}

def test_card_inventory_report():
    assert m.card_inventory_report(service(),1,"cus_a",year=2027,month=1)["complete"]

def test_require_complete_cards():
    with pytest.raises(ValueError):m.require_complete_cards({"complete":False})
