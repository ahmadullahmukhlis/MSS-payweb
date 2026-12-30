from contextlib import contextmanager
import pytest
from pyweb.queue import Queue


@pytest.mark.parametrize("broken",[False,True])
def test_status_batch_closes_result_before_transaction_exit(broken):
    class Result:
        closed=False
        def mappings(self):return self
        def __iter__(self):
            yield {"id":1,"name":"task"}
            if broken:raise RuntimeError("read failed")
        def close(self):self.closed=True
    result=Result()
    class Session:
        def execute(self,statement):return result
    class DB:
        @contextmanager
        def transaction(self):
            try:yield Session()
            finally:assert result.closed
    queue=Queue(DB())
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):queue.status_many([1,2])
    else:
        assert queue.status_many([2,1])=={2:None,1:{"id":1,"name":"task"}}
