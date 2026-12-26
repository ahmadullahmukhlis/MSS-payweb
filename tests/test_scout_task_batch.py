from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_task_batch import task_statuses,wait_tasks
def engine():
    e=object.__new__(MeiliEngine);e.index="products"
    e.task=Mock(return_value="succeeded")
    return e
def allowed(*a):return True

def test_snapshot_order_and_counts():
    e=engine();e.task.side_effect=["processing","failed"]
    r=task_statuses(e,1,allowed,[2,1])
    assert r["tasks"]==({"id":2,"state":"processing"},{"id":1,"state":"failed"})
    assert r["counts"]["failed"]==1 and not r["complete"]

def test_all_success():
    e=engine()
    r=wait_tasks(e,1,allowed,[1,2])
    assert r["successful"] and r["reason"]=="complete"

def test_terminal_not_polled_again():
    e=engine();e.task.side_effect=["succeeded","processing","succeeded"]
    r=wait_tasks(e,1,allowed,[1,2],sleep=lambda _:None)
    assert r["polls"]==2 and [c.args for c in e.task.call_args_list]==[(1,),(2,),(2,)]

def test_poll_budget():
    e=engine();e.task.return_value="processing"
    r=wait_tasks(e,1,allowed,[1],max_polls=2,sleep=lambda _:None)
    assert r["reason"]=="poll-budget" and r["polls"]==2 and not r["complete"]

def test_shared_deadline():
    e=engine()
    r=wait_tasks(e,1,allowed,[1,2],timeout=1,clock=iter([0,0,1]).__next__)
    assert r["reason"]=="deadline" and r["counts"]["unobserved"]==1
    e.task.assert_called_once_with(1)

def test_failure_stop():
    e=engine();e.task.return_value="failed"
    r=wait_tasks(e,1,allowed,[1,2],stop_on_failure=True)
    assert r["reason"]=="failure" and not r["successful"]
    e.task.assert_called_once_with(1)

def test_authorize_all_before_read():
    e=engine()
    with pytest.raises(PermissionError):task_statuses(e,1,lambda a,index,i:i==1,[1,2])
    e.task.assert_not_called()

def test_reauthorize():
    e=engine();policy=Mock(side_effect=[True,False])
    with pytest.raises(PermissionError):wait_tasks(e,1,policy,[1])
    e.task.assert_not_called()

def test_invalid_selection():
    e=engine()
    for ids in ([],[True],[1,1],[-1],list(range(101))):
        with pytest.raises(ValueError):task_statuses(e,1,allowed,ids)
    e.task.assert_not_called()

def test_invalid_policy():
    e=engine()
    with pytest.raises(ValueError):wait_tasks(e,1,allowed,[1],timeout=float("nan"))
    e.task.assert_not_called()
