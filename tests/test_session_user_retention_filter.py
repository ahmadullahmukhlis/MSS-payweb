from unittest.mock import MagicMock
import pytest
from pyweb.browser_session_retention import prune_browser_sessions

def test_invalid_user_scope_never_queries():
    db=MagicMock()
    with pytest.raises(ValueError,match="Invalid user identity"):
        prune_browser_sessions(db,user_id=True)
    db.transaction.assert_not_called()

def test_user_scope_applies_to_selection_and_delete():
    db=MagicMock()
    session=db.transaction.return_value.__enter__.return_value
    session.scalars.return_value=["a"]
    session.execute.return_value.rowcount=1
    assert prune_browser_sessions(db,user_id=7,now=100)=={"removed":1,"more":False}
    for call in (session.scalars.call_args,session.execute.call_args):
        stmt=call.args[0]
        assert "user_id" in str(stmt)
        assert 7 in stmt.compile().params.values()
