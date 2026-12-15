from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

def test_status_page_filters_job_name():
    db=MagicMock()
    queue=Queue(db)
    with pytest.raises(ValueError):queue.status_page(name="")
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.mappings.return_value.all.return_value=[]
    assert queue.status_page(state="failed",name="old-job")=={"items":[],"next_cursor":None}
    params=session.execute.call_args.args[0].compile().params
    assert "old-job" in params.values() and "failed" in params.values()
