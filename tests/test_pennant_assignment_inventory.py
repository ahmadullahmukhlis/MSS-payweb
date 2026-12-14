import pytest
from pyweb import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_assignment_inventory import assignment_page

def test_inventory_distinguishes_false_and_absent():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    flags=Features(db,{"a":Feature(10000),"b":Feature(0)})
    a=Assignments(db)
    try:
        a.set("a","alice",False);a.set("a","bob",True);a.set("b","secret",True)
        r=assignment_page(flags,1,"a",lambda *x:True,limit=1)
        assert r=={"assignments":[{"subject":"alice","enabled":False}],"next_after":"alice"}
        assert assignment_page(flags,1,"a",lambda *x:True,after="alice")=={"assignments":[{"subject":"bob","enabled":True}],"next_after":None}
        with pytest.raises(PermissionError):assignment_page(flags,1,"a",lambda *x:False)
    finally:db.engine.dispose()
