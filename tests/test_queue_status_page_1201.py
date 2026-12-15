from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_status_page_excludes_payload_and_returns_cursor():
    db=MagicMock()
    queue=Queue(db)
    with pytest.raises(ValueError):queue.status_page(limit=0)
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.mappings.return_value.all.return_value=[{"id":1},{"id":2}]
    assert queue.status_page(limit=1,state="pending")=={"items":[{"id":1}],"next_cursor":1}
    stmt=session.execute.call_args.args[0]
    assert "payload" not in stmt.selected_columns.keys()
    assert "lease_token" not in stmt.selected_columns.keys()
