import os,uuid
from types import SimpleNamespace
from sqlalchemy.exc import IntegrityError
from sqlalchemy import delete
import pytest
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.pennant_conditional import compare_assignment_states
from pyweb.pennant_conditional_insert import mysql_duplicate
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_variant_assignments import PersistentExperiment,VariantAssignment,AssignmentState

def allow(*a):return True

@pytest.mark.parametrize("original,expected",[
    (Exception(1062,"duplicate"),True),(Exception(1048,"null"),False),
    (Exception("1062"),False),(SimpleNamespace(errno=1062),True),
    (SimpleNamespace(errno=1213),False)])
def test_duplicate_classifier(original,expected):
    assert mysql_duplicate(IntegrityError("insert",{},original)) is expected

def test_invalidated_connection_not_conflict():
    assert not mysql_duplicate(IntegrityError("insert",{},Exception(1062),connection_invalidated=True))

@pytest.fixture
def setup():
    db=Database(os.getenv("PYWEB_ORM_TEST_DATABASE_URL","sqlite://"))
    for model in (FeatureAssignment,VariantAssignment):model.__table__.create(db.engine,checkfirst=True)
    feature="test-"+uuid.uuid4().hex
    f=Features(db,{feature:Feature(10000)})
    e=PersistentExperiment(f,feature,{"control":5000,"new":5000},control="control")
    try:yield f,e,feature,Assignments(db)
    finally:
        with db.transaction() as s:
            s.execute(delete(VariantAssignment).where(VariantAssignment.feature==feature))
            s.execute(delete(FeatureAssignment).where(FeatureAssignment.feature==feature))
        db.engine.dispose()

def apply(f,rows):
    return compare_assignment_states(f,1,rows,authorize=allow,confirmed=True)

def test_feature_create_and_conflict(setup):
    f,e,n,a=setup
    assert apply(f,[(n,"z",None,True)])
    assert not apply(f,[(n,"a",None,False),(n,"z",None,False)])
    assert a.get_many("a",[n])=={} and a.get_many("z",[n])=={n:True}

def test_feature_mixed_transition(setup):
    f,e,n,a=setup
    assert apply(f,[(n,"a",None,True)])
    assert apply(f,[(n,"a",True,None),(n,"b",None,False)])
    assert a.get_many("a",[n])=={} and a.get_many("b",[n])=={n:False}

def test_single_variant_create_conflict(setup):
    f,e,n,a=setup
    opts=dict(actor=1,authorize=allow)
    state=AssignmentState("control")
    assert e.compare_assignment("a",expected=None,replacement=state,**opts)
    assert not e.compare_assignment("a",expected=None,replacement=AssignmentState("new"),**opts)
    assert e.inspect_assignment("a",**opts)==state

def test_variant_batch_rollback(setup):
    f,e,n,a=setup
    opts=dict(actor=1,authorize=allow)
    state=AssignmentState("control")
    assert e.compare_assignments([("z",None,state)],**opts)
    assert not e.compare_assignments([("a",None,state),("z",None,state)],**opts)
    assert e.assignment_inventory(["a","z"],**opts)=={"a":None,"z":state}
