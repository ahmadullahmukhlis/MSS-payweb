from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.queue import Queue


@pytest.mark.parametrize("count",[0,1])
def test_renew_closes_result_before_supervisor_touch(count):
    class Result:
        closed=False
        rowcount=count
        def close(self):self.closed=True
    result=Result()
    class DB:
        @contextmanager
        def transaction(self):
            try:yield SimpleNamespace(execute=lambda stmt:result)
            finally:assert result.closed
    queue=Queue(DB())
    touched=[]
    def touch(worker):
        assert result.closed
        touched.append(worker)
    queue._supervisor=SimpleNamespace(touch=touch)
    assert queue._renew(1,"token")==bool(count)
    assert touched==([queue.worker_id] if count else [])


def test_ready_ids_without_registered_handlers_needs_no_database():
    assert Queue(object()).ready_ids(now=0)==()
