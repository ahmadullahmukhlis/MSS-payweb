from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.pennant import Feature,Features
from pyweb.pennant_prerequisites import DependentFeatures
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        FeatureAssignment.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():
            yield s

def catalog():
    db=DB()
    features=Features(db,{"a":Feature(0),"b":Feature(10000),"c":Feature(10000),
                          "d":Feature(10000,lambda principal:principal=="admin")})
    return db,DependentFeatures(features,{"b":["a"],"c":["b"],"d":["a"]})

def test_matrix_order_and_transitive_dependencies():
    db,features=catalog()
    Assignments(db).set("a","first",True)
    before=db.calls
    rows=features.subject_decisions([("second","admin"),("first","user")],names=["d","c"])
    assert db.calls==before+1
    assert list(rows)==["second","first"]
    assert list(rows["first"])==["d","c"]
    assert rows["second"]["c"]["blocked_by"]==("b",)
    assert rows["first"]["c"]["enabled"]
    assert rows["first"]["d"]["base_reason"]=="ineligible"

def test_snapshot_matches_individual():
    db,features=catalog()
    rows=[("a","user"),("b","admin")]
    assert features.subject_snapshots(rows)=={s:features.snapshot(s,p) for s,p in rows}

def test_denial_before_assignment_query():
    db,features=catalog()
    with pytest.raises(PermissionError):
        features.authorized_subject_decisions("operator",[("a","user"),("b","admin")],
            authorize=lambda actor,subject,p,names:subject=="a",names=["c"])
    assert db.calls==0

def test_authorization_includes_transitive_names():
    db,features=catalog()
    calls=[]
    features.authorized_subject_decisions("operator",[("a","user")],
        authorize=lambda *args:calls.append(args) or True,names=["c"])
    assert calls==[("operator","a","user",("a","b","c"))]

def test_duplicate_and_empty_selection():
    db,features=catalog()
    assert features.subject_snapshots([("a","user")],names=[])=={"a":{}}
    assert db.calls==0
    with pytest.raises(ValueError):
        features.authorized_subject_decisions("operator",[("a","u"),("a","v")],authorize=lambda *a:True)
    assert db.calls==0
