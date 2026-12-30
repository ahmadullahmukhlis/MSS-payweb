from contextlib import contextmanager
import pytest
from pyweb.queue import Queue


def test_empty_handler_report_and_invalid_names():
    queue=Queue(object())
    assert queue.ready_handlers(now=0)==()
    for name in (" ","x"*201,"bad\n"):
        with pytest.raises(ValueError,match="Invalid handler selection"):
            queue.missing_handlers([name])


@pytest.mark.parametrize("broken",[False,True])
def test_ready_handler_report_closes_result(broken):
    class Result:
        closed=False
        def __iter__(self):
            yield "task"
            if broken:raise RuntimeError("read failed")
        def close(self):self.closed=True
    result=Result()
    class Session:
        def scalars(self,stmt):return result
    class DB:
        @contextmanager
        def transaction(self):
            try:yield Session()
            finally:assert result.closed
    queue=Queue(DB())
    queue.register("task",lambda payload:None)
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):
            queue.ready_handlers(now=0)
    else:assert queue.ready_handlers(now=0)==("task",)
