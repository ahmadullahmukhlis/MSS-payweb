from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

def test_group_unicode_preflight_is_atomic():
    db=Mock()
    queue=Queue(db)
    queue.register("task",lambda payload:None)
    jobs=[("task",{"name":"سلام"}),("task",{"name":chr(0xd800)})]
    for dispatch in (queue.batch,queue.chain):
        with pytest.raises(ValueError,match="Invalid job payload"):dispatch(jobs)
    db.transaction.assert_not_called()
