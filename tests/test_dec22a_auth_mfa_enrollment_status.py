import pytest
import pyweb.auth_mfa_enrollment_status as m
def test_name():
    with pytest.raises(ValueError):m.mfa_action_name(" ")
def test_policy():
    with pytest.raises(ValueError):m.mfa_freshness_policy(901)
def test_fresh():assert m.mfa_proof_fresh(1,121) and not m.mfa_proof_fresh(1,122)
def test_actions():assert m.mfa_action_policy({"pay":30})=={"pay":30}
def test_unknown():
    with pytest.raises(PermissionError):m.mfa_action_age({"pay":30},"other")
def test_enrollment():
    with pytest.raises(PermissionError):m.mfa_require_enrolled({"enabled":False,"recovery_codes_remaining":0})
def test_require(monkeypatch):
    monkeypatch.setattr(m,"mfa_snapshot",lambda *_:{"enabled":True,"recovery_codes_remaining":2})
    assert m.mfa_require_fresh(None,1,"pay",actions={"pay":30},verify=lambda *_:10,now=20)==1
def test_dependency():
    class Auth:current_user=lambda self:{"id":1}
    assert callable(m.mfa_action_dependency(Auth(),"pay",actions={"pay":30},verify=lambda *_:1,clock=lambda:2))
def test_execute(monkeypatch):
    monkeypatch.setattr(m,"mfa_snapshot",lambda *_:{"enabled":True,"recovery_codes_remaining":2})
    assert m.mfa_action_execute(None,1,"pay",lambda uid:uid+1,actions={"pay":30},verify=lambda *_:10,now=20)==2
def test_report():assert m.mfa_action_report({"pay":30})==({"action":"pay","maximum_age":30},)
