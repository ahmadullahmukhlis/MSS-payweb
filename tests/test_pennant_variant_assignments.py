import time
import pytest
from pyweb.database import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_variant_assignments import PersistentExperiment,VariantAssignment,AssignmentState

def setup():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    VariantAssignment.__table__.create(db.engine)
    f=Features(db,{"checkout":Feature(10000)})
    return db,f,PersistentExperiment(f,"checkout",{"control":10000,"new":0},control="control")

def change(e,expected,replacement,subject="u"):
    return e.compare_assignment(subject,expected=expected,replacement=replacement,actor="admin",authorize=lambda *a:True)

def test_persistence_and_conflict():
    db,f,e=setup()
    new=AssignmentState("new")
    assert change(e,None,new)
    assert not change(e,None,AssignmentState("control"))
    other=PersistentExperiment(f,"checkout",{"control":10000,"new":0},control="control")
    assert other.decide("u","user").variant=="new"
    assert other.decide("u","user").reason=="stored_assignment"
    assert not change(other,AssignmentState("control"),None)
    assert change(other,new,None)
    assert e.decide("u","user").variant=="control"

def test_gate_namespace_and_expiry():
    db,f,e=setup()
    assert change(e,None,AssignmentState("new"))
    other=PersistentExperiment(f,"checkout",{"control":10000,"new":0},control="control",namespace="other")
    assert other.decide("u","user").variant=="control"
    Assignments(db).set("checkout","u",False)
    assert e.decide("u","user").reason=="disabled"
    assert e.decide("u",None).reason=="ineligible"
    Assignments(db).remove("checkout","u")
    assert change(e,AssignmentState("new"),AssignmentState("new",int(time.time())-1))
    assert e.decide("u","user").reason=="allocation"

def test_authorization_and_stale_variant():
    db,f,e=setup()
    with pytest.raises(PermissionError):
        e.compare_assignment("u",expected=None,replacement=AssignmentState("new"),actor="admin",authorize=lambda *a:False)
    assert change(e,None,AssignmentState("new"))
    with pytest.raises(PermissionError):
        e.inspect_assignment("u",actor="admin",authorize=lambda *a:False)
    assert e.inspect_assignment("u",actor="admin",authorize=lambda *a:True)==AssignmentState("new")
    other=PersistentExperiment(f,"checkout",{"control":10000,"other":0},control="control")
    assert other.decide("u","user").reason=="stale_assignment"
    assert change(other,AssignmentState("new"),None)
