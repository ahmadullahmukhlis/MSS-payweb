import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_conditional import *

@pytest.fixture
def features():
    engine=create_engine("sqlite://")
    FeatureAssignment.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin():
                yield s
    f=Features(DB(),{"a":Feature(),"b":Feature()})
    Assignments(f.db).set("a","u",False)
    Assignments(f.db).set("b","u",True)
    yield f
    engine.dispose()

def allow(*args): return True

def test_plan(features):
    assert conditional_assignment_plan(features,[("b","u",True,False),("a","u",False,True)])[0][0]=="a"
    with pytest.raises(ValueError): conditional_assignment_plan(features,[("a","u",False,True)]*2)

def test_authorization(features):
    with pytest.raises(PermissionError): authorize_assignment_plan(features,"admin",[("a","u",False,True)],lambda *a:False)

def test_atomic_rollback(features):
    assert not compare_assignment_batch(features,"admin",[("a","u",False,True),("b","u",False,True)],allow)
    assert Assignments(features.db).get_many("u",["a","b"])=={"a":False,"b":True}

def test_required_conflict(features):
    with pytest.raises(AssignmentConflict): require_assignment_batch(features,"admin",[("a","u",True,False)],allow)

def test_subject(features):
    assert compare_subject_assignments(features,"admin","u",{"a":(False,True),"b":(True,False)},allow)
    assert Assignments(features.db).get_many("u",["a","b"])=={"a":True,"b":False}

def test_feature_subjects(features):
    assert compare_feature_subjects(features,"admin","a",{"u":(False,True)},allow)

def test_enable(features):
    assert conditional_enable(features,"admin","a",["u"],allow)

def test_disable(features):
    assert conditional_disable(features,"admin","b",["u"],allow)

def test_clear(features):
    assert conditional_clear(features,"admin","a",{"u":False},allow)
    assert Assignments(features.db).get_many("u",["a"])=={}

def test_report(features):
    assert assignment_batch_report(features,[("a","u",False,True),("b","u",True,None)])=={"count":2,"enabled":1,"disabled":0,"removed":1}
