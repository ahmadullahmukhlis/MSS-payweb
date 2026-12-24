from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment
from pyweb.pennant_variant_assignments import PersistentExperiment,VariantAssignment,AssignmentState

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        for model in (FeatureAssignment,VariantAssignment):model.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def exp():
    db=DB()
    service=PersistentExperiment(Features(db,{"feature":Feature(10000)}),"feature",
            {"control":5000,"new":5000},control="control")
    yield service
    db.engine.dispose()

OPTIONS=dict(actor=1,authorize=lambda *a:True)
A=AssignmentState("control")
B=AssignmentState("new",100)

def test_create_replace_remove_and_missing_conflict(exp):
    assert exp.compare_assignments([("a",None,A),("b",None,B)],**OPTIONS)
    assert exp.compare_assignments([("a",A,B),("b",B,None),("c",None,A)],**OPTIONS)
    assert exp.assignment_inventory(["a","b","c"],**OPTIONS)=={"a":B,"b":None,"c":A}
    assert not exp.compare_assignments([("a",B,None),("z",A,B)],**OPTIONS)
    assert exp.assignment_inventory(["a"],**OPTIONS)=={"a":B}

def test_insert_conflict_rolls_back_other_insert(exp):
    assert exp.compare_assignments([("z",None,A)],**OPTIONS)
    assert not exp.compare_assignments([("a",None,B),("z",None,B)],**OPTIONS)
    assert exp.assignment_inventory(["a","z"],**OPTIONS)=={"a":None,"z":A}

def test_stale_expected_can_be_removed(exp):
    with exp.features.db.transaction() as s:
        s.add(VariantAssignment(namespace=exp.rollout.namespace,feature=exp.name,subject="a",variant="obsolete",expires=None))
    assert exp.compare_assignments([("a",AssignmentState("obsolete"),None)],**OPTIONS)

def test_denial_and_validation_precede_transaction(exp):
    before=exp.features.db.calls
    with pytest.raises(PermissionError):
        exp.compare_assignments([("a",None,A),("b",None,B)],actor=1,authorize=lambda a,f,s,r:s=="a")
    with pytest.raises(ValueError):
        exp.compare_assignments([("a",None,A),("a",None,B)],**OPTIONS)
    with pytest.raises(ValueError):
        exp.compare_assignments([("a",None,AssignmentState("unknown"))],**OPTIONS)
    assert exp.features.db.calls==before
