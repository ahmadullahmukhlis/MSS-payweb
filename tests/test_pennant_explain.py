import pytest
from pyweb import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_explain import explain_feature

def test_explanation_matches_precedence():
    db=Database("sqlite://");FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"reports":Feature(10000,lambda p:p is True)})
    try:
        def explain(p):return explain_feature(flags,1,"reports","a",p,lambda *a:True)
        assert explain(True)["reason"]=="rollout" and explain(True)["active"]
        Assignments(db).set("reports","a",False)
        assert explain(True)=={"feature":"reports","active":False,"reason":"override"}
        Assignments(db).set("reports","a",True)
        assert explain(False)=={"feature":"reports","active":False,"reason":"ineligible"}
        with pytest.raises(PermissionError):explain_feature(flags,1,"reports","a",True,lambda *a:False)
    finally:db.engine.dispose()
