import pytest
from pyweb.telescope_query_budget import budget_readiness,budget_require_ready

def test_readiness():
    rows={"/ok":{"requests":100,"over_budget":1},"/bad":{"requests":100,"over_budget":10},"/new":{"requests":0,"over_budget":0}}
    report=budget_readiness(rows,minimum_requests=10)
    assert report["failed"]==("/bad",) and report["insufficient"]==("/new",)
    assert not report["ready"]
    with pytest.raises(RuntimeError):budget_require_ready(rows,minimum_requests=10)
    assert budget_require_ready({"/ok":rows["/ok"]})["ready"]
