from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_standalone_status_page():
    db=MagicMock()
    queue=Queue(db)
    with pytest.raises(ValueError):queue.status_page(standalone=True,group="a"*32)
    with pytest.raises(ValueError):queue.status_page(standalone=1)
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.mappings.return_value.all.return_value=[]
    assert queue.status_page(standalone=True)=={"items":[],"next_cursor":None}
    assert "group_id IS NULL" in str(session.execute.call_args.args[0])
