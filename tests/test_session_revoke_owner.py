from unittest.mock import MagicMock
import pytest
from pyweb.security import Sessions,digest

def test_revoke_owner_with_exception():
    db=MagicMock()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=2
    assert Sessions(db).revoke_user(7,except_token="a"*43)==2
    stmt=session.execute.call_args.args[0]
    assert 7 in stmt.compile().params.values()
    assert digest("a"*43) in stmt.compile().params.values()
    assert "user_id" in str(stmt) and "!=" in str(stmt)

def test_invalid_owner_rejected():
    db=MagicMock()
    with pytest.raises(ValueError):Sessions(db).revoke_user(True)
    db.transaction.assert_not_called()
