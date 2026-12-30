import pytest
from pyweb.queue import Queue


def test_batch_payload_errors_precede_database_access():
    queue=Queue(object())
    queue.register("send",lambda payload:None)
    recursive=[]
    recursive.append(recursive)
    for invalid in (object(),float("nan"),chr(0xD800),recursive):
        with pytest.raises(ValueError,match="Invalid job payload"):
            queue.dispatch_many([("send",{"ok":True},0),("send",invalid,0)])
        with pytest.raises(ValueError,match="Invalid job payload"):
            queue.dispatch_each("send",[invalid])
