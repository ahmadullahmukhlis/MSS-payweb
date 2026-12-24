from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,event,select
from sqlalchemy.orm import Session
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment
from pyweb.pennant_conditional import compare_assignment_batch

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        FeatureAssignment.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def flags():
    db=DB()
    with db.transaction() as s:
        s.add_all([FeatureAssignment(feature="a",subject=k,enabled=v) for k,v in
            [("one",False),("two",False),("three",True),("four",True)]])
    yield Features(db,{"a":Feature(0)})
    db.engine.dispose()

def snapshot(flags):
    with flags.db.transaction() as s:
        return dict(s.execute(select(FeatureAssignment.subject,FeatureAssignment.enabled)).all())

def test_grouped_update_and_delete(flags):
    sql=[]
    def observe(conn,cursor,stmt,*args):sql.append(stmt)
    event.listen(flags.db.engine,"before_cursor_execute",observe)
    try:
        assert compare_assignment_batch(flags,1,[("a","one",False,True),("a","two",False,True),
            ("a","three",True,False),("a","four",True,None)],lambda *a:True)
    finally:event.remove(flags.db.engine,"before_cursor_execute",observe)
    assert len(sql)==3
    assert snapshot(flags)=={"one":True,"two":True,"three":False}

def test_conflict_rolls_back_all_groups(flags):
    before=snapshot(flags)
    assert not compare_assignment_batch(flags,1,[("a","one",False,True),
        ("a","three",False,None)],lambda *a:True)
    assert snapshot(flags)==before

def test_noop_and_authorization(flags):
    assert compare_assignment_batch(flags,1,[("a","one",False,False)],lambda *a:True)
    with pytest.raises(PermissionError):
        compare_assignment_batch(flags,1,[("a","one",False,True)],lambda *a:False)
    assert not snapshot(flags)["one"]
