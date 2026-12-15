from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_status_page_group_filter():
    db=MagicMock()
    queue=Queue(db)
    with pytest.raises(ValueError):queue.status_page(group="bad")
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.mappings.return_value.all.return_value=[]
    group="a"*32
    assert queue.status_page(group=group,state="pending")=={"items":[],"next_cursor":None}
    params=session.execute.call_args.args[0].compile().params
    assert group in params.values() and "pending" in params.values()
