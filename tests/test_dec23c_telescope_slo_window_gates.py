from pyweb.telescope_slo import *
from contextlib import contextmanager
import pytest
from pyweb.database import Database
from pyweb.request_diagnostics import RequestEntry
class Session:
    def execute(self,stmt): return self
    def one(self): return (100,1)
class DB:
    @contextmanager
    def transaction(self): yield Session()
def report(): return request_slo(DB(),route="/items",now=100)

def test_slo_validate():
    assert slo_validate(report())["samples"]==100

def test_slo_error_rate():
    assert slo_error_rate(report())==.01

def test_slo_budget_consumption():
    assert slo_budget_consumption(report())==1

def test_slo_burn_rate():
    assert slo_burn_rate(report(),9900)==1

def test_slo_compare():
    assert slo_compare(report(),report())["success_delta"]==0

def test_slo_require_met():
    assert slo_require_met(report())["met"]

@pytest.fixture
def real_db():
    db=Database("sqlite://")
    RequestEntry.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            for index in range(100):
                session.add(RequestEntry(request_id=f"{index:032x}",route="/items",method="GET",
                    status=503 if index==0 else 200,duration_ms=10,queries=0,incomplete=False,recorded=90))
            session.add(RequestEntry(request_id="f"*32,route="/other",method="GET",
                status=503,duration_ms=10,queries=0,incomplete=False,recorded=90))
        yield db
    finally:
        db.dispose()

def test_slo_route_batch(real_db):
    rows=slo_route_batch(real_db,["/items","/missing"],actor="u",authorize=lambda *a:True,now=100)
    assert tuple(rows)==("/items","/missing")
    assert rows["/items"]==request_slo(real_db,route="/items",now=100)
    assert rows["/items"]["samples"]==100 and rows["/items"]["bad"]==1
    assert rows["/missing"]["samples"]==0 and rows["/missing"]["met"] is None
    with pytest.raises(PermissionError):
        slo_route_batch(None,["/items","/other"],actor="u",authorize=lambda actor,route:route=="/items",now=100)

def test_slo_route_summary():
    assert slo_route_summary({"/items":report()})["samples"]==100

def test_slo_route_gate(real_db):
    assert slo_route_gate(real_db,["/items"],actor="u",authorize=lambda *a:True,now=100)["/items"]["met"] is True
    with pytest.raises(RuntimeError,match="SLO unmet"):
        slo_route_gate(real_db,["/items"],actor="u",authorize=lambda *a:True,now=100,target_basis_points=10000)
    with pytest.raises(RuntimeError,match="insufficient samples"):
        slo_route_gate(real_db,["/missing"],actor="u",authorize=lambda *a:True,now=100)

def test_slo_window_comparison():
    assert slo_window_comparison(DB(),route="/items",minutes=1,now=120)["change"]["sample_delta"]==0
