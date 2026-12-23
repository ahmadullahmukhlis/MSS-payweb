import pytest
from pyweb.database import Database
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
@pytest.fixture
def a():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    obj=Assignments(db)
    obj.set("beta","one",True)
    obj.set("beta","two",False)
    try: yield obj
    finally: db.dispose()

def test_set_subjects(a):
    assert a.set_subjects("beta",{"three":True})==1

def test_subject_overrides(a):
    assert a.subject_overrides("beta",["one","missing"])=={"one":True}

def test_remove_subjects(a):
    assert a.remove_subjects("beta",["one","missing"])==1

def test_subject_states(a):
    assert a.subject_states("beta",["one","two","missing"])=={"one":True,"two":False,"missing":False}

def test_missing_subjects(a):
    assert a.missing_subjects("beta",["one","missing"])==("missing",)

def test_feature_summary(a):
    assert a.feature_summary("beta")=={"enabled":1,"disabled":1,"total":2}

def test_subject_summary(a):
    assert a.subject_summary("one")=={"enabled":1,"disabled":0,"total":1}

def test_feature_page(a):
    assert a.feature_page("beta",limit=1)["next_after"]=="one"

def test_compare_and_remove(a):
    assert a.compare_and_remove("beta","one",True)

def test_clear_disabled(a):
    assert a.clear_disabled("beta")==1
