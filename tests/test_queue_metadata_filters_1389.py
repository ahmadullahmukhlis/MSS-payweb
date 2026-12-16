from unittest.mock import MagicMock
import pytest
from pyweb.queue import Queue

@pytest.mark.parametrize("options,fragment,bad",[
 ({"grouped":True},"group_id IS NOT NULL",{"grouped":True,"standalone":True}),
 ({"registered_only":True},"name IN",{"registered_only":1}),
 ({"available_before":100},"available <=",{"available_before":-1}),
 ({"available_after":100},"available >=",{"available_after":True}),
 ({"min_attempts":2},"attempts >=",{"min_attempts":-1}),
])
def test_metadata_filter(options,fragment,bad):
    db=MagicMock();queue=Queue(db)
    queue.register("task",lambda payload:None)
    with pytest.raises(ValueError):queue.status_page(**bad)
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.mappings.return_value.all.return_value=[]
    assert queue.status_page(**options)=={"items":[],"next_cursor":None}
    assert fragment in str(session.execute.call_args.args[0])
