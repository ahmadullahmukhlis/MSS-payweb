import pytest
from pyweb import feature_rollout as m
from contextlib import contextmanager
from types import SimpleNamespace
class DB:
    def __init__(self):self.rows={}
    @contextmanager
    def transaction(self):yield self
    def get(self,model,key):return self.rows.get(key)
def rollout():return m.FeatureRollout(DB())

def test_with_namespace():
    assert rollout().with_namespace("new").namespace=="new"

def test_bucket_percent():
    assert 0<=rollout().bucket_percent("x","a")<100

def test_cohort():
    assert rollout().cohort("x",["a","b"],10000)==("a","b")

def test_excluded_cohort():
    assert rollout().excluded_cohort("x",["a","b"],0)==("a","b")

def test_assignment_override():
    r=rollout();r.db.rows[("x","a")]=SimpleNamespace(enabled=False);assert r.assignment_override("x","a") is False

def test_decision():
    assert rollout().decision("x","a",basis_points=10000,eligible=False)["reason"]=="ineligible"

def test_evaluate_many():
    from pyweb.database import Database
    db=Database("sqlite://")
    m.FeatureAssignment.__table__.create(db.engine)
    try:
        m.Assignments(db).set("x","b",False)
        r=m.FeatureRollout(db)
        rows=r.evaluate_many("x",["a","b"],basis_points=10000)
        assert rows["a"]["enabled"] and rows["a"]["reason"]=="bucket"
        assert not rows["b"]["enabled"] and rows["b"]["reason"]=="override"
    finally:db.engine.dispose()

def test_cohort_change():
    assert rollout().cohort_change("x",["a","b"],0,10000)=={"added":("a","b"),"removed":()}

def test_cohort_summary():
    assert rollout().cohort_summary("x",["a"],10000)=={"total":1,"included":1,"excluded":0}

def test_bucket_histogram():
    assert sum(rollout().bucket_histogram("x",["a","b"]))==2
