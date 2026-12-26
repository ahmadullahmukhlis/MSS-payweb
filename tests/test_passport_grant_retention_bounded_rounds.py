import pytest
from pyweb import passport_machine_retention as retention

def test_bounded_rounds(monkeypatch):
    calls=[]
    def prune(service,clients,**options):
        calls.append(options["now"])
        return {"removed":2,"more":len(calls)<3}
    monkeypatch.setattr(retention,"expired_grant_selection",prune)
    result=retention.prune_client_grant_rounds(None,["client"],actor="owner",authorize=lambda *args:True,now=100,rounds=2)
    assert calls==[100,100]
    assert result["removed"]==4 and result["more"]
    with pytest.raises(ValueError):retention.prune_client_grant_rounds(None,[],actor=None,authorize=None,rounds=0)
