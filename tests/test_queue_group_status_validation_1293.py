from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_group_status_preflight():
    db=MagicMock()
    queue=Queue(db)
    for group in (None,True,"bad","A"*32):
        with pytest.raises(ValueError):queue.group_status(group)
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[("done",2),("pending",1)]
    result=queue.group_status("a"*32)
    assert result["total"]==3
    assert not result["complete"]
    assert not result["finished"]
