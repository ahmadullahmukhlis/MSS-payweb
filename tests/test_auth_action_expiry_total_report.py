from pyweb import auth_account_action_revocation as actions

def test_expiry_report(monkeypatch):
    monkeypatch.setattr(actions,"action_expiry_summary",lambda *args,**kwargs:{"verify-email":{"active":1,"expired":2},"reset-password":{"active":0,"expired":3}})
    report=actions.action_expiry_report(None,1,now=100)
    assert report["total"]==6 and report["active"]==1 and report["expired"]==5
    assert report["active_purposes"]==("verify-email",)
    assert report["clear"] is False
