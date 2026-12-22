import pytest
from pyweb.notification_action_links import *
A=NotificationAction("View","https://example.com/view?id=1")
O=["https://example.com"];P=["/view"];Q=["id"]
def test_keys():assert action_query_keys(A)==("id",)
def test_paths():assert action_path_policy(P)==("/view",)
def test_path():
    with pytest.raises(PermissionError):action_require_path(A,["/other"])
def test_query():
    with pytest.raises(PermissionError):action_require_query(A,[])
def test_fragment():
    with pytest.raises(PermissionError):action_require_no_fragment(NotificationAction("A","https://example.com/#a"))
def test_admit():assert action_route_admit(A,O,P,Q)==A
def test_inventory():assert action_route_inventory([A],O,P,Q)==(A,)
def test_payload():assert action_route_payload({},[A],O,P,Q)["actions"]==[A.as_dict()]
def test_report():assert action_route_report([A],O,P,Q)["count"]==1
def test_authorize():
    with pytest.raises(PermissionError):action_route_authorized([A],O,P,Q,actor=None,authorize=lambda *_:True)
