from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.queue import Queue


def test_worker_closes_claim_and_completion_results(monkeypatch):
    monkeypatch.setattr("pyweb.queue_callbacks.reconcile",lambda db:0)
    results=[]
    class Result:
        closed=False
        rowcount=1
        def close(self):self.closed=True
    class Session:
        def execute(self,statement):
            assert all(r.closed for r in results)
            result=Result()
            results.append(result)
            return result
        def scalars(self,statement):
            assert all(r.closed for r in results)
            return SimpleNamespace(first=lambda:SimpleNamespace(id=1,name="task",payload="null",attempts=0,group_id=None,chain_step=None))
    class DB:
        @contextmanager
        def transaction(self):
            try:yield Session()
            finally:assert all(r.closed for r in results)
    queue=Queue(DB())
    seen=[]
    queue.register("task",lambda payload:seen.append(payload))
    assert queue.once()
    assert seen==[None]
    assert len(results)==3
