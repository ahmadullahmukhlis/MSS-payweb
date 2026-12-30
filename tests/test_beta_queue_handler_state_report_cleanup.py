from contextlib import contextmanager
import pytest
from pyweb.queue import Queue


def test_empty_handler_report_avoids_transaction():
    assert Queue(object()).state_counts_for([])=={}


@pytest.mark.parametrize("broken",[False,True])
def test_handler_report_closes_results_before_transaction_exit(broken):
    class Result:
        closed=False
        def __iter__(self):
            yield "task","pending",2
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
        with pytest.raises(RuntimeError,match="read failed"):
            queue.state_counts_for(["task","missing"])
    else:
        assert queue.state_counts_for(["task","missing"])=={"task":{"pending":2},"missing":{}}
