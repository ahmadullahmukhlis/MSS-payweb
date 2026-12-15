from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue
from pyweb.horizon_job_page import job_page

def test_group_filter_preserves_authorization_and_query():
    db=MagicMock();q=Queue(db);q.register("task",lambda x:None)
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[]
    group="a"*32
    assert job_page(q,1,["task"],lambda *a:True,group_id=group)=={"jobs":[],"next_after":None}
    assert group in session.execute.call_args.args[0].compile().params.values()
    with pytest.raises(PermissionError):
        job_page(q,1,["task"],lambda *a:False,group_id=group)

def test_invalid_group():
    q=Queue(None);q.register("task",lambda x:None)
    with pytest.raises(ValueError,match="Invalid group identity"):
        job_page(q,1,["task"],lambda *a:True,group_id="invalid")
