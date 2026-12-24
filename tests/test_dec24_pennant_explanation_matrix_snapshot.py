from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment
from pyweb.pennant_explain import explain_feature,explain_feature_batch,explain_subject_matrix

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
    with db.transaction() as s:s.add(FeatureAssignment(feature="a",subject="one",enabled=False))
    yield Features(db,{"a":Feature(10000),"b":Feature(10000,lambda p:p=="staff")})
    db.engine.dispose()

def test_batch_single_read_and_equivalent(flags):
    before=flags.db.calls
    rows=explain_feature_batch(flags,1,["b","a"],"one","staff",lambda *a:True)
    assert flags.db.calls==before+1
    assert rows==tuple(explain_feature(flags,1,n,"one","staff",lambda *a:True) for n in ["b","a"])

def test_matrix_order_reasons_and_single_read(flags):
    before=flags.db.calls
    seen=[]
    rows=explain_subject_matrix(flags,1,["b","a"],[("two","guest"),("one","staff")],
        lambda actor,name,subject:seen.append((name,subject)) or True)
    assert flags.db.calls==before+1
    assert seen==[("b","two"),("a","two"),("b","one"),("a","one")]
    assert rows["one"]==({"feature":"b","active":True,"reason":"rollout"},
                         {"feature":"a","active":False,"reason":"override"})
    assert rows["two"][0]["reason"]=="ineligible"

def test_denial_before_read(flags):
    before=flags.db.calls
    with pytest.raises(PermissionError):
        explain_subject_matrix(flags,1,["a","b"],[("one","staff")],lambda a,n,s:n=="a")
    assert flags.db.calls==before

def test_duplicate_and_async_policy(flags):
    with pytest.raises(ValueError):
        explain_subject_matrix(flags,1,["a"],[("one",1),("one",2)],lambda *a:True)
    async def authorize(*args):return True
    with pytest.raises(TypeError):
        explain_subject_matrix(flags,1,["a"],[("one",1)],authorize)
