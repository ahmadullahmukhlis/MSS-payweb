import pytest
from pyweb.queue_handler_latency_metrics import latency_objective_budget

def test_budget():
    rows=[{"handler":"a","outcome":"completed","seconds":1} for _ in range(9)]
    rows.append({"handler":"a","outcome":"failed","seconds":0})
    result=latency_objective_budget(rows,threshold=1,objective=.9)
    assert result["allowed_bad"]==1 and result["burn_rate"]==1
    assert result["good"]==9 and not result["exceeded"]
    assert latency_objective_budget(rows,threshold=0,objective=.9)["exceeded"]
    assert latency_objective_budget([],threshold=1)["attainment"] is None
    with pytest.raises(ValueError):latency_objective_budget(rows,threshold=float("nan"))
