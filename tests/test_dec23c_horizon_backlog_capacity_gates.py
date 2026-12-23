from pyweb.horizon_job_backlog import *
ROWS=[{"name":"a","pending":4,"waiting":1,"running":2,"failed":1,"due":3,"oldest_due_seconds":20}]

def test_backlog_validate():
    assert backlog_validate(ROWS)==tuple(ROWS)

def test_backlog_totals():
    assert backlog_totals(ROWS)["pending"]==4

def test_backlog_due_ratio():
    assert backlog_due_ratio(ROWS)==.75

def test_backlog_oldest():
    assert backlog_oldest(ROWS)==20

def test_backlog_overdue_handlers():
    assert backlog_overdue_handlers(ROWS,minimum_age=10)==("a",)

def test_backlog_capacity():
    assert backlog_capacity(ROWS,{"a":2})["a"]["excess"]==1

def test_backlog_changes():
    assert backlog_changes(ROWS,ROWS)["a"]["due"]==0

def test_backlog_rank():
    assert backlog_rank(ROWS)==("a",)

def test_backlog_readiness():
    assert backlog_readiness(ROWS,max_due=3,max_failed=1,max_age=20)["ready"]

def test_require_backlog_ready():
    assert require_backlog_ready(ROWS,max_due=3,max_failed=1,max_age=20)["ready"]
