import pytest
from pyweb.horizon_job_backlog import backlog_rank,backlog_overdue_handlers,backlog_capacity

def test_bad_rank():
    with pytest.raises(ValueError):backlog_rank([],field=[])

def test_age_bound():
    with pytest.raises(ValueError):backlog_overdue_handlers([],minimum_age=2**63)


def test_age_boundary():
    assert backlog_overdue_handlers([],minimum_age=2**63-1)==()
    for age in (-1,True,2**63):
        with pytest.raises(ValueError):backlog_overdue_handlers([],minimum_age=age)
