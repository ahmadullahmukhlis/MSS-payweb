import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_delete_batch import delete_confirmed_progress,deletion_digest

class Engine(MeiliEngine):
    def __init__(self):
        self.index="products"
        self.calls=[]
    def delete_documents(self,identities):
        self.calls.append(identities)
        return len(self.calls)

def run(engine,**options):
    ids=["a","b","c"]
    return delete_confirmed_progress(engine,1,ids,lambda *a:True,
        expected=deletion_digest(engine,ids),size=2,**options)

def test_success_and_progress():
    e=Engine();seen=[]
    result=run(e,wait=lambda *a:"succeeded",on_progress=seen.append)
    assert result["completed"]==("a","b","c")
    assert result["pending"]==()
    assert e.calls==[["a","b"],["c"]]
    assert len(seen)==2

def test_failed_task_stops():
    e=Engine()
    result=run(e,wait=lambda *a:"failed")
    assert result["pending"]==("a","b","c")
    assert result["completed"]==()
    assert e.calls==[["a","b"]]

def test_uncertain_task_is_not_counted():
    e=Engine()
    def wait(engine,task):
        if task==1:return "succeeded"
        raise TimeoutError()
    result=run(e,wait=wait)
    assert result["completed"]==("a","b")
    assert result["pending"]==("c",)
    assert result["uncertain_task"]==2
    assert result["error_type"]=="TimeoutError"

def test_preflight_denial_and_changed_confirmation():
    e=Engine();ids=["a","b"]
    with pytest.raises(PermissionError):
        delete_confirmed_progress(e,1,ids,lambda u,i,k:k=="a",expected=deletion_digest(e,ids))
    with pytest.raises(ValueError):
        delete_confirmed_progress(e,1,ids,lambda *a:True,expected="0"*64)
    assert e.calls==[]
