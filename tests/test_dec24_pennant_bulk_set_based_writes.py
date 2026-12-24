from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,select,event
from sqlalchemy.orm import Session
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment
from pyweb.pennant_bulk import change_assignments

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        FeatureAssignment.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def flags():
    db=DB()
    with db.transaction() as s:
        s.add_all([FeatureAssignment(feature="a",subject="one",enabled=True),
                   FeatureAssignment(feature="b",subject="one",enabled=False)])
    yield Features(db,{"a":Feature(0),"b":Feature(0)})
    db.engine.dispose()

def snapshot(flags):
    with flags.db.transaction() as s:
        return {(r.feature,r.subject):r.enabled for r in s.scalars(select(FeatureAssignment))}

def test_insert_update_delete_in_two_statements(flags):
    statements=[]
    def record(conn,cursor,statement,*args):statements.append(statement)
    event.listen(flags.db.engine,"before_cursor_execute",record)
    try:
        count=change_assignments(flags,1,[("a","one",False),("b","one",None),
            ("a","new",True),("b","new",False)],lambda *a:True)
    finally:event.remove(flags.db.engine,"before_cursor_execute",record)
    assert count==4
    assert len(statements)==2
    assert snapshot(flags)=={("a","one"):False,("a","new"):True,("b","new"):False}

def test_denial_before_database(flags):
    before=flags.db.calls
    with pytest.raises(PermissionError):
        change_assignments(flags,1,[("a","one",False),("b","one",None)],lambda a,f,*_:f=="a")
    assert flags.db.calls==before
    assert snapshot(flags)=={("a","one"):True,("b","one"):False}

def test_async_policy_rejected_before_transaction(flags):
    async def permit(*args):return True
    before=flags.db.calls
    with pytest.raises(TypeError):
        change_assignments(flags,1,[("a","one",False)],permit)
    assert flags.db.calls==before

def test_missing_delete_and_duplicate(flags):
    assert change_assignments(flags,1,[("a","missing",None)],lambda *a:True)==1
    with pytest.raises(ValueError):
        change_assignments(flags,1,[("a","one",True),("a","one",False)],lambda *a:True)
