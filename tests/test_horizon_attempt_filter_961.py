from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue
from pyweb.horizon_job_page import job_page

def test_attempt_filter_preserves_scope():
    db=MagicMock();q=Queue(db);q.register("work",lambda data:None)
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[]
    assert job_page(q,1,["work"],lambda *a:True,min_attempts=3)=={"jobs":[],"next_after":None}
    stmt=session.execute.call_args.args[0]
    assert "attempts >=" in str(stmt)
    assert 3 in stmt.compile().params.values()
    with pytest.raises(PermissionError):
        job_page(q,1,["work"],lambda *a:False,min_attempts=3)
    with pytest.raises(ValueError):
        job_page(q,1,["work"],lambda *a:True,min_attempts=True)
