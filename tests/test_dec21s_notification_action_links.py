import pytest
from pyweb import notification_action_links as a
A=a.NotificationAction("View","https://example.com/a")
B=a.NotificationAction("Edit","https://example.com/b")
def test_from_dict(): assert a.NotificationAction.from_dict(A.as_dict())==A
def test_label(): assert A.with_label("Open").label=="Open"
def test_origin(): assert A.origin()=="https://example.com"
def test_require():
    assert A.require_origin(["https://example.com"])==A
    with pytest.raises(PermissionError): A.require_origin(["https://other.example"])
def test_inventory():
    assert a.action_inventory([A,B])==(A,B)
    with pytest.raises(ValueError): a.action_inventory([A,A])
def test_documents(): assert a.action_documents([A])==(A.as_dict(),)
def test_from_documents(): assert a.action_from_documents([A.as_dict()])==(A,)
def test_find(): assert a.action_for_label([A,B],"Edit")==B
def test_trusted(): assert a.action_trusted_inventory([A,B],["https://example.com"])==(A,B)
def test_payload(): assert a.action_payload({"title":"Hi"},[A],["https://example.com"])=={"title":"Hi","actions":[A.as_dict()]}
