import pytest
from pyweb.notification_preference_delivery import *
C={"mail":lambda *a:None}
R=[{"recipient":"a","requested":["mail"],"preferences":{"mail":True}}]
def plans():return recipient_delivery_plans(C,R)
def allow(*a):return True
def test_requests():
    with pytest.raises(ValueError):recipient_requests(R+R)
def test_plans():assert plans()["a"].selected==("mail",)
def test_report():assert recipient_delivery_report(plans())["selected"]=={"mail":1}
def test_auth():
    with pytest.raises(PermissionError):recipient_delivery_authorize(plans(),None,allow)
def test_budget():
    with pytest.raises(ValueError):recipient_delivery_budget(plans(),0)
def test_execute(monkeypatch):
    import pyweb.notification_preference_delivery as m
    monkeypatch.setattr(m,"fanout",lambda c,r,msg,selected:msg)
    assert recipient_delivery_execute(C,R,lambda r:"hi",actor=1,authorize=allow)=={"a":"hi"}
def test_preview():assert recipient_delivery_preview(C,R,actor=1,authorize=allow)["recipients"]==1
def test_suppressed():assert recipient_delivery_suppressed({"a":DeliveryPlan((),("mail",))})==("a",)
def test_changes():assert recipient_delivery_changes(plans(),{"a":DeliveryPlan((),("mail",))})["a"]["removed"]==("mail",)
def test_provider():assert recipient_preference_provider(C,["mail"],lambda _:{"mail":True})("a").selected==("mail",)
