from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_job_status_is_metadata_only():
    database=MagicMock()
    queue=Queue(database)
    with pytest.raises(ValueError):queue.status(True)
    database.transaction.assert_not_called()
    session=database.transaction.return_value.__enter__.return_value
    result=session.execute.return_value.mappings.return_value
    result.first.return_value={"id":1,"name":"mail","state":"pending"}
    assert queue.status(1)=={"id":1,"name":"mail","state":"pending"}
    stmt=session.execute.call_args.args[0]
    assert "payload" not in stmt.selected_columns.keys()
    assert "lease_token" not in stmt.selected_columns.keys()
    result.first.return_value=None
    assert queue.status(2) is None
