from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_query_budget import query_budget_batch,query_budget

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        RequestEntry.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():
            yield s

def test_grouped_matches_individual_and_excludes_invalid_samples():
    db=DB()
    with db.transaction() as s:
        for i,(route,queries,stamp,incomplete) in enumerate([
            ("/a",2,100,False),("/a",10,99,False),("/b",4,100,False),
            ("/a",100,101,False),("/a",100,1,True),("/a",100,0,False),
            ("/hidden",100,100,False)]):
            s.add(RequestEntry(request_id=str(i),route=route,method="GET",status=200,duration_ms=1,
                queries=queries,recorded=stamp,incomplete=incomplete))
    before=db.calls
    auth=[]
    result=query_budget_batch(db,"u",{"/b":4,"/a":3,"/empty":0},
        lambda a,r:auth.append(r) or True,minutes=1,now=100)
    assert db.calls==before+1
    assert list(result)==auth==["/b","/a","/empty"]
    assert result["/a"]=={"requests":2,"queries":12,"maximum":10,"over_budget":1,"average":6}
    assert result["/b"]["over_budget"]==0
    for route,threshold in [("/b",4),("/a",3),("/empty",0)]:
        assert result[route]==query_budget(db,"u",route,lambda *a:True,threshold=threshold,minutes=1,now=100)

def test_denial_precedes_query():
    db=DB()
    with pytest.raises(PermissionError):
        query_budget_batch(db,"u",{"/a":1,"/b":2},lambda a,r:r=="/a")
    assert db.calls==0

def test_empty_batch_and_validation():
    db=DB()
    assert query_budget_batch(db,"u",{},lambda *a:True,now=0)=={}
    with pytest.raises(ValueError):
        query_budget_batch(db,"u",{},lambda *a:True,minutes=True)
    assert db.calls==0

def test_async_authorization_is_rejected():
    async def authorize(*args):
        return True
    db=DB()
    with pytest.raises(TypeError):
        query_budget_batch(db,"u",{"/a":1},authorize)
    assert db.calls==0
