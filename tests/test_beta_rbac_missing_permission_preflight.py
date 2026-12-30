import pytest
from pyweb.authorization import Authorization


def test_permission_report_preflight_precedes_grant_lookup():
    access=Authorization(object())
    assert access.missing_permissions(1)==()
    assert access.decisions(1,[])=={}
    for selection in (("",),([],),("read",)*101):
        with pytest.raises(ValueError):
            access.missing_permissions(1,*selection)
    with pytest.raises(ValueError,match="Invalid user identity"):
        access.missing_permissions(True)


def test_missing_permission_report_preserves_order_and_deduplicates(monkeypatch):
    access=Authorization(object())
    calls=[]
    def grants(uid):
        calls.append(uid)
        return ["read"]
    monkeypatch.setattr(access,"permissions",grants)
    assert access.missing_permissions(1,"write","read","delete","write")==("write","delete")
    assert calls==[1]
