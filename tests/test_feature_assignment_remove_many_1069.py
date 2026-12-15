import pytest
from pyweb.database import Database
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment

def test_remove_many_is_subject_scoped():
    db=Database("sqlite:///:memory:")
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set_many("user",{"one":True,"two":True,"keep":True})
    a.set("one","other",True)
    with pytest.raises(ValueError):a.remove_many("user",["one","one"])
    assert a.enabled("one","user")
    assert a.remove_many("user",["one","two"])==2
    assert not a.enabled("one","user")
    assert a.enabled("keep","user") and a.enabled("one","other")
    db.engine.dispose()
