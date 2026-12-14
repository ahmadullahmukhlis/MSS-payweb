import pytest
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.pennant_bulk import change_assignments
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments

def test_atomic_policy_and_reset():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"a":Feature(0),"b":Feature(0)})
    assignments=Assignments(db)
    try:
        with pytest.raises(PermissionError):
            change_assignments(flags,1,[("a","u",True),("b","u",True)],lambda actor,f,s,v:f=="a")
        assert not assignments.enabled("a","u")
        assert change_assignments(flags,1,[("a","u",True),("b","u",False)],lambda *args:True)==2
        assert assignments.enabled("a","u")
        assert change_assignments(flags,1,[("a","u",None)],lambda *args:True)==1
        assert not assignments.enabled("a","u")
        with pytest.raises(ValueError):
            change_assignments(flags,1,[("a","u",True),("a","u",False)],lambda *args:True)
    finally: db.engine.dispose()
