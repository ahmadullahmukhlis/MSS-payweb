import pytest
from sqlalchemy import event
from pyweb.database import Database
from pyweb.pennant import Feature,Features
from pyweb.persistent_feature_assignments import FeatureAssignment,Assignments

def setup():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    f=Features(db,{"a":Feature(10000,lambda p:p=="eligible"),"b":Feature(0)})
    Assignments(db).set("b","one",True)
    Assignments(db).set("a","two",True)
    return db,f

def test_matches_single_subject_decisions_with_one_query():
    db,f=setup()
    subjects=[("one","eligible"),("two","denied"),("three","eligible")]
    expected={s:f.decisions(s,p) for s,p in subjects}
    queries=[]
    @event.listens_for(db.engine,"before_cursor_execute")
    def count(conn,cursor,statement,params,context,many):
        if statement.lstrip().upper().startswith("SELECT"):
            queries.append(statement)
    assert f.subject_decisions(subjects)==expected
    assert len(queries)==1
    assert expected["two"]["a"]["reason"]=="ineligible"

def test_order_and_empty_selection():
    db,f=setup()
    result=f.subject_decisions([("two","eligible"),("one","eligible")],names=["b","a"])
    assert list(result)==["two","one"]
    assert list(result["two"])==["b","a"]
    assert f.subject_decisions([("one","eligible")],names=[])=={"one":{}}
    assert f.subject_decisions([])=={}

@pytest.mark.parametrize("subjects,names",[
    ([("one","eligible"),("one","eligible")],None),
    ([("",None)],None),([("one",)],None),
    ([("one",None)],["unknown"]),([("one",None)],["a","a"]),
    ([(str(i),None) for i in range(501)],None)])
def test_reject_invalid_inputs(subjects,names):
    db,f=setup()
    with pytest.raises(ValueError):
        f.subject_decisions(subjects,names=names)

def test_matrix_budget():
    db,f=setup()
    large=Features(db,{str(i):Feature() for i in range(100)})
    with pytest.raises(ValueError):
        large.subject_decisions([(str(i),None) for i in range(51)])
