import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.pennant_assignment_inventory import *
from pyweb.pennant import Feature

@pytest.fixture
def features():
    engine=create_engine("sqlite://")
    FeatureAssignment.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin(): yield s
    f=Features(DB(),{"flag":Feature(),"other":Feature()})
    Assignments(f.db).set("flag","a",True)
    Assignments(f.db).set("flag","b",False)
    Assignments(f.db).set("flag","c",True)
    yield f
    engine.dispose()

def allow(*args): return True

def test_scope(features):
    with pytest.raises(PermissionError): assignment_scope(features,"u","flag",lambda *a:False)

def test_filtered_page(features):
    assert assignment_filtered_page(features,"u","flag",allow,enabled=True,limit=1)=={"assignments":[{"subject":"a","enabled":True}],"next_after":"a"}

def test_counts(features):
    assert assignment_counts(features,"u","flag",allow)=={"enabled":2,"disabled":1}

def test_count_batch(features):
    assert assignment_count_batch(features,"u",["flag","other"],allow)["other"]=={"enabled":0,"disabled":0}

def test_lookup(features):
    assert assignment_subject_lookup(features,"u","flag","b",allow) is False
    assert assignment_subject_lookup(features,"u","flag","missing",allow) is None

def test_selection(features):
    assert assignment_subject_selection(features,"u","flag",["b","missing"],allow)=={"b":False,"missing":None}

def test_pages(features):
    assert len(list(assignment_filtered_pages(features,"u","flag",allow,limit=1)))==3

def test_collect(features):
    assert assignment_collect_filtered(features,"u","flag",allow,limit=1,max_pages=1)["complete"] is False
    with pytest.raises(ValueError): assignment_collect_filtered(features,"u","flag",allow,maximum=1)

def test_ratio(features):
    assert assignment_override_ratio(features,"u","flag",allow)==2/3

def test_gate(features):
    assert not assignment_inventory_gate(features,"u","flag",allow,maximum_enabled=1,maximum_disabled=1)["ready"]
