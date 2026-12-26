import pytest
from pyweb.horizon_job_backlog import backlog_drain_estimates

def row(name,due):
    return {"name":name,"pending":due,"due":due,"running":0,"waiting":0,"failed":0,"oldest_due_seconds":10 if due else None}

def test_estimates():
    rows=[row("a",10),row("b",4),row("c",0)]
    result=backlog_drain_estimates(rows,{"a":3,"b":2,"c":0})
    assert result["estimated_parallel_seconds"]==4
    assert result["handlers"]["c"]["estimated_seconds"]==0
    blocked=backlog_drain_estimates(rows,{"a":0,"b":2,"c":0})
    assert blocked["blocked"]==("a",)
    assert blocked["estimated_parallel_seconds"] is None
    with pytest.raises(ValueError):backlog_drain_estimates(rows,{"a":1})
