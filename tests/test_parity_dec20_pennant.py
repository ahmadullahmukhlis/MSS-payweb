from pyweb.pennant import Features

def test_decision_summary(monkeypatch):
    service=object.__new__(Features)
    monkeypatch.setattr(service,"decisions",lambda *args,**kwargs:{
        "a":{"reason":"rollout","enabled":True},
        "b":{"reason":"assignment","enabled":False}})
    assert service.decision_summary("subject",None)=={
        "ineligible":{"enabled":0,"disabled":0},
        "assignment":{"enabled":0,"disabled":1},
        "rollout":{"enabled":1,"disabled":0}}
