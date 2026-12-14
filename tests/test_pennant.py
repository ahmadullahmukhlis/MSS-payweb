from pyweb import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
import pytest

def test_bulk_rollout_and_eligibility_precedence():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    try:
        flags=Features(db,{"reports":Feature(10000,lambda p:p["paid"]),"beta":Feature(0)})
        assert flags.snapshot("a",{"paid":True})=={"reports":True,"beta":False}
        Assignments(db).set("beta","a",True)
        Assignments(db).set("reports","a",True)
        assert flags.snapshot("a",{"paid":False})=={"reports":False,"beta":True}
        assert not flags.active("beta","b",{"paid":True})
        with pytest.raises(ValueError):flags.snapshot("a",{},names=["unknown"])
    finally:db.engine.dispose()
