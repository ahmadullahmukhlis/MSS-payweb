import pytest
from pyweb.database import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_subject_reset import reset_subject
def test_reset_selected_subject_preserves_other_overrides():
    db=Database("sqlite://");FeatureAssignment.__table__.create(db.engine)
    try:
        catalog=Features(db,{"a":Feature(10000),"b":Feature(0)})
        assignments=Assignments(db)
        for subject in ("one","two"):
            for name in ("a","b"):assignments.set(name,subject,False)
        with pytest.raises(PermissionError):reset_subject(catalog,1,"one",["a","b"],lambda actor,name,*a:name=="a")
        assert not catalog.active("a","one",{})
        assert reset_subject(catalog,1,"one",["a"],lambda *a:True)=={"removed":1}
        assert catalog.active("a","one",{}) and not catalog.active("a","two",{})
        assert reset_subject(catalog,1,"one",["b"],lambda *a:True)=={"removed":1}
    finally:db.engine.dispose()
