from pyweb.database import Database
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment

def test_get_many_distinguishes_missing_and_false():
    db=Database("sqlite:///:memory:")
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many("user",{"on":True,"off":False})
    a.set("missing","other",True)
    assert list(a.get_many("user",["off","missing","on"]).items())==[("off",False),("on",True)]
    assert a.get_many("user",[])=={}
    db.engine.dispose()
