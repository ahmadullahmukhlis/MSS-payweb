import pytest
from pyweb.database import Database
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment

def test_batch_assignments_are_scoped_and_validated():
    db=Database("sqlite:///:memory:")
    FeatureAssignment.__table__.create(db.engine)
    a=Assignments(db)
    a.set("one","other",True)
    assert a.set_many("user",{"one":False,"two":True})==2
    assert not a.enabled("one","user",default=True)
    assert a.enabled("two","user")
    assert a.enabled("one","other")
    with pytest.raises(ValueError):a.set_many("user",{"one":True,"two":1})
    assert not a.enabled("one","user")
    db.engine.dispose()
