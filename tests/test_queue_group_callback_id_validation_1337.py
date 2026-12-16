from unittest.mock import Mock
import pytest
from pyweb.queue import Queue

def test_invalid_callback_group_ids_fail_before_sql():
    db=Mock()
    queue=Queue(db)
    for group in (None,True,"bad","A"*32):
        with pytest.raises(ValueError):queue.group_callbacks(group)
    db.transaction.assert_not_called()
