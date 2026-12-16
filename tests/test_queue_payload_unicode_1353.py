from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

def test_invalid_unicode_job_payload_is_rejected_before_enqueue():
    db=Mock()
    queue=Queue(db)
    queue.register("task",lambda payload:None)
    with pytest.raises(ValueError,match="Invalid job payload"):queue.dispatch("task",{"name":chr(0xd800)})
    db.transaction.assert_not_called()
