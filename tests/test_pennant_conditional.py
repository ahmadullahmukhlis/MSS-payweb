import pytest
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_conditional import compare_assignment

def test_conditional_override_updates_and_reset():
    db=Database("sqlite://");FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"reports":Feature(0)})
    assignments=Assignments(db)
    try:
        def change(expected,enabled):
            return compare_assignment(flags,1,"reports","alice",expected=expected,enabled=enabled,authorize=lambda *a:True)
        assert not change(False,True)
        assignments.set("reports","alice",False)
        assert change(False,True)
        assert not change(False,None)
        assert assignments.enabled("reports","alice")
        with pytest.raises(PermissionError):
            compare_assignment(flags,1,"reports","alice",expected=True,enabled=False,authorize=lambda *a:False)
        assert change(True,None)
        assert not assignments.enabled("reports","alice")
        assert not change(True,False)
    finally:db.engine.dispose()
