from unittest.mock import patch
from pyweb.orm_keyset_checkpoint_runner import CheckpointResult

def _mock_run(fn):
    with patch('pyweb.orm_keyset_checkpoint_runner.run_checkpointed',return_value=CheckpointResult(2,1,2)):
        return fn(None,None,lambda rows:None,lambda key:None)
def _mock_resume(fn):
    with patch('pyweb.orm_keyset_checkpoint_runner.run_checkpointed',return_value=CheckpointResult(2,1,2)):
        return fn(None,None,lambda rows:None,lambda:0,lambda key:None)
def _mock_after(fn,row):
    with patch('pyweb.orm_keyset_checkpoint_runner.run_checkpointed',return_value=CheckpointResult(2,1,4)):
        return fn(row,None,None,lambda rows:None,lambda key:None)
from pyweb.orm_keyset_checkpoint_runner import checkpoint_bounds, checkpoint_capacity, checkpoint_result_document, checkpoint_result_merge, checkpoint_result_budget, checkpoint_run_checked, checkpoint_resume, checkpoint_after_result, checkpoint_handler_map, checkpoint_require_progress

def test_checkpoint_bounds():
    row=CheckpointResult(2,1,2)
    assert checkpoint_bounds(10,2)==(10,2)


def test_checkpoint_capacity():
    row=CheckpointResult(2,1,2)
    assert checkpoint_capacity(10,2)==20


def test_checkpoint_result_document():
    row=CheckpointResult(2,1,2)
    assert checkpoint_result_document(row)['processed']==2


def test_checkpoint_result_merge():
    row=CheckpointResult(2,1,2)
    assert checkpoint_result_merge(row,CheckpointResult(0,0,None)).last_key==2


def test_checkpoint_result_budget():
    row=CheckpointResult(2,1,2)
    assert checkpoint_result_budget(row,size=2,max_pages=1)['within_budget']


def test_checkpoint_run_checked():
    row=CheckpointResult(2,1,2)
    assert _mock_run(checkpoint_run_checked).processed==2


def test_checkpoint_resume():
    row=CheckpointResult(2,1,2)
    assert _mock_resume(checkpoint_resume).last_key==2


def test_checkpoint_after_result():
    row=CheckpointResult(2,1,2)
    assert _mock_after(checkpoint_after_result,row).processed==4


def test_checkpoint_handler_map():
    row=CheckpointResult(2,1,2)
    assert checkpoint_handler_map(lambda v:v+1,sum)((1,2))==5


def test_checkpoint_require_progress():
    row=CheckpointResult(2,1,2)
    assert checkpoint_require_progress(row) is row
