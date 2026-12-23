import pytest
from pyweb import horizon_job_backlog as m
@pytest.fixture
def rows():return [{'name':'email','pending':5,'waiting':1,'running':1,'failed':2,'due':3,'oldest_due_seconds':120},{'name':'report','pending':1,'waiting':0,'running':0,'failed':0,'due':0,'oldest_due_seconds':None}]

def test_validate_backlog_rows(rows):
    assert len(m.validate_backlog_rows(rows))==2

def test_backlog_delayed(rows):
    assert m.backlog_delayed(rows)==('email',)

def test_backlog_due_order(rows):
    assert m.backlog_due_order(rows)[0]['name']=='email'

def test_backlog_state_totals(rows):
    assert m.backlog_state_totals(rows)['pending']==6

def test_backlog_due_ratio(rows):
    assert m.backlog_due_ratio(rows)==.5

def test_backlog_limits(rows):
    assert m.backlog_limits(rows,max_due=2,max_age=60,max_failed=1)['email']==('due','age','failed')

def test_backlog_require_limits(rows):
    with pytest.raises(RuntimeError):m.backlog_require_limits(rows,max_due=0,max_age=0,max_failed=0)

def test_backlog_delta(rows):
    assert m.backlog_delta(rows,rows)['email']['due']==0

def test_backlog_top_failed(rows):
    assert m.backlog_top_failed(rows)[0]['failed']==2

def test_inspect_backlog_limits(rows):
    with pytest.raises(TypeError):m.inspect_backlog_limits(None,None,[],None,max_due=1,max_age=1,max_failed=1)
