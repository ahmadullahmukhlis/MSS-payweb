from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_slo import slo_route_batch,request_slo

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        RequestEntry.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

def test_grouped_equivalence_and_boundaries():
    db=DB()
    with db.transaction() as s:
        for i,(route,method,status,duration,incomplete,stamp) in enumerate([
            ("/a","GET",200,10,False,100),("/a","GET",503,1,False,100),
            ("/a","GET",200,501,False,99),("/a","GET",200,1,True,99),
            ("/a","POST",200,1,False,100),("/b","GET",200,500,False,100),
            ("/a","GET",200,1,False,40),("/a","GET",200,1,False,101)]):
            s.add(RequestEntry(request_id=str(i),route=route,method=method,status=status,
                duration_ms=duration,queries=0,incomplete=incomplete,recorded=stamp))
    before=db.calls
    options=dict(now=100,minutes=1,method="GET",minimum_samples=2)
    result=slo_route_batch(db,["/b","/a","/empty"],actor=1,authorize=lambda *a:True,**options)
    assert db.calls==before+1
    assert list(result)==["/b","/a","/empty"]
    assert result["/a"]["bad"]==3
    assert result["/b"]["met"] is None
    assert result["/empty"]["samples"]==0
    assert result=={r:request_slo(db,route=r,**options) for r in result}

def test_denial_and_preflight():
    with pytest.raises(PermissionError):
        slo_route_batch(None,["/a","/b"],actor=1,authorize=lambda u,r:r=="/a")
    with pytest.raises(ValueError):
        slo_route_batch(None,[[]],actor=1,authorize=lambda *a:True)
    with pytest.raises(ValueError):
        slo_route_batch(None,["/a"],actor=1,authorize=lambda *a:True,minutes=True)
