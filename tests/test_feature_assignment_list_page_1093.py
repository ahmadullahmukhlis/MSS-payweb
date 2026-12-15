from pyweb.database import Database
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment

def test_assignment_page_owner_and_cursor():
    db=Database("sqlite:///:memory:")
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many("user",{"a":True,"c":False})
    a.set("b","other",True)
    assert a.page("user",limit=1)=={"data":[{"feature":"a","enabled":True}],"next_after":"a"}
    assert a.page("user",after="a",limit=1)=={"data":[{"feature":"c","enabled":False}],"next_after":None}
    db.engine.dispose()
