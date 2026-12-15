from pyweb.database import Database
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
import pytest

def test_filtered_assignment_pagination():
    db=Database("sqlite:///:memory:")
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many("user",{"a":True,"b":False,"c":False})
    a.set("d","other",False)
    assert a.page("user",enabled=False,limit=1)=={"data":[{"feature":"b","enabled":False}],"next_after":"b"}
    assert a.page("user",enabled=False,after="b")=={"data":[{"feature":"c","enabled":False}],"next_after":None}
    with pytest.raises(ValueError):a.page("user",enabled=0)
    db.engine.dispose()
