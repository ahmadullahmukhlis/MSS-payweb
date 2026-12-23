from pyweb.telescope_slo import *
from contextlib import contextmanager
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

def test_slo_route_batch():
    assert len(slo_route_batch(DB(),["/items"],actor="u",authorize=lambda *a:True,now=100))==1

def test_slo_route_summary():
    assert slo_route_summary({"/items":report()})["samples"]==100

def test_slo_route_gate():
    assert slo_route_gate(DB(),["/items"],actor="u",authorize=lambda *a:True,now=100)["/items"]["met"]

def test_slo_window_comparison():
    assert slo_window_comparison(DB(),route="/items",minutes=1,now=120)["change"]["sample_delta"]==0
