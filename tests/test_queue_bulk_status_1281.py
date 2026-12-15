from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_status_many_returns_missing_and_redacts_payload():
    db=MagicMock()
    queue=Queue(db)
    assert queue.status_many([])=={}
    with pytest.raises(ValueError):queue.status_many([1,True])
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.mappings.return_value=[{"id":1,"state":"pending"}]
    assert queue.status_many([2,1])=={2:None,1:{"id":1,"state":"pending"}}
    assert "payload" not in session.execute.call_args.args[0].selected_columns.keys()
