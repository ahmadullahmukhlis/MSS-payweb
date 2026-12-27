import pytest
from pyweb.horizon_job_backlog import backlog_rank,backlog_overdue_handlers,backlog_capacity

def test_bad_rank():
    with pytest.raises(ValueError):backlog_rank([],field=[])

def test_age_bound():
    with pytest.raises(ValueError):backlog_overdue_handlers([],minimum_age=2**63)
