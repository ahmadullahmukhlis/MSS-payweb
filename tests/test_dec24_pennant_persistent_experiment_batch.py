from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments
from pyweb.pennant_variant_assignments import PersistentExperiment,VariantAssignment,AssignmentState

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        FeatureAssignment.__table__.create(self.engine)
        VariantAssignment.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def experiment():
    db=DB()
    flags=Features(db,{"checkout":Feature(10000)})
    exp=PersistentExperiment(flags,"checkout",{"control":10000,"new":0},control="control",
                             eligible=lambda p:p=="staff")
    yield exp
    db.engine.dispose()

def seed(exp,subject,variant,expires=None,namespace=None):
    with exp.features.db.transaction() as s:
        s.add(VariantAssignment(namespace=namespace or exp.rollout.namespace,feature=exp.name,
                                subject=subject,variant=variant,expires=expires))

def test_batch_matches_individual_with_two_reads(experiment):
    exp=experiment
    seed(exp,"a","new")
    seed(exp,"expired","new",0)
    seed(exp,"obsolete","removed")
    seed(exp,"foreign","new",namespace="other")
    seed(exp,"disabled","new")
    Assignments(exp.features.db).set(exp.name,"disabled",False)
    subjects=[("a","staff"),("expired","staff"),("obsolete","staff"),
              ("foreign","staff"),("disabled","staff"),("visitor","guest"),("anonymous",None)]
    before=exp.features.db.calls
    result=exp.decisions(subjects)
    assert exp.features.db.calls==before+2
    assert result==tuple(exp.decide(s,p) for s,p in subjects)
    assert [r.reason for r in result]==["stored_assignment","allocation","stale_assignment","allocation","disabled","ineligible","ineligible"]

def test_inventory_authorizes_all_before_read(experiment):
    exp=experiment
    seed(exp,"a","new")
    before=exp.features.db.calls
    with pytest.raises(PermissionError):
        exp.assignment_inventory(["a","b"],actor="operator",authorize=lambda a,f,s,action:s=="a")
    assert exp.features.db.calls==before
    rows=exp.assignment_inventory(["b","a"],actor="operator",authorize=lambda *a:True)
    assert rows=={"b":None,"a":AssignmentState("new")}
    assert list(rows)==["b","a"]
    assert exp.features.db.calls==before+1

def test_inventory_returns_expired_assignment_for_management(experiment):
    seed(experiment,"a","new",0)
    assert experiment.assignment_inventory(["a"],actor="operator",authorize=lambda *a:True)["a"]==AssignmentState("new",0)

def test_invalid_and_empty_batches(experiment):
    before=experiment.features.db.calls
    assert experiment.decisions([])==()
    with pytest.raises(ValueError):experiment.decisions([("a","staff"),("a","guest")])
    with pytest.raises(ValueError):experiment.assignment_inventory(["a","a"],actor="operator",authorize=lambda *a:True)
    assert experiment.features.db.calls==before
