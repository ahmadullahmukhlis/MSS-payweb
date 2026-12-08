from pyweb.database import Database
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments

def test_assignments():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set("beta","user1",True)
    assert a.enabled("beta","user1")
    assert not a.enabled("beta","user2")
    a.set("beta","user1",False)
    assert not a.enabled("beta","user1",default=True)
    assert a.remove("beta","user1")
    assert a.enabled("beta","user1",default=True)
