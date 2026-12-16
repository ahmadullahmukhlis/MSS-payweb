from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

def test_unregister_removes_context_registration():
    db=Mock()
    queue=Queue(db)
    queue.register("task",lambda payload,ctx:None,with_context=True)
    assert queue.unregister("task")
    assert "task" not in queue.handlers
    assert "task" not in queue.context_handlers
    assert not queue.unregister("task")
    with pytest.raises(ValueError):queue.dispatch("task")
    db.transaction.assert_not_called()
