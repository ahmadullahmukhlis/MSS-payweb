import pytest
from pyweb.notification_preference_policy import *
P=NotificationPreferences(["email"])
def test_digest():assert len(preference_digest(P))==64
def test_patch():assert preference_patch(P,channels={"sms":True}).channel_enabled("sms")
def test_preview():assert preference_patch_preview(P,topics={"news":True})["changes"]["muted"]==("news",)
def test_confirm():
    with pytest.raises(RuntimeError):preference_confirm_patch(P,"bad")
def test_restricted():
    with pytest.raises(PermissionError):preference_restricted_patch(P,P,channels={"sms":True})
def test_auth():
    with pytest.raises(PermissionError):preference_patch_authorized(P,actor=None,authorize=lambda *_:True)
def test_cas():assert preference_cas_update(lambda _:P,lambda *_:True,"u",preference_digest(P),channels={"sms":True}).channel_enabled("sms")
def test_batch():assert preference_patch_batch({"a":P},{"a":{"topics":{"news":True}}})["a"].topic_muted("news")
def test_changes():assert preference_patch_changes({"a":P},{"a":P})=={}
def test_matrix():assert preference_delivery_matrix({"a":P},["email","sms"],"news")["a"]["allowed"]==("email",)
