from unittest.mock import Mock
import pytest
from pyweb.security import Sessions

def test_invalid_revocation_exception_does_not_touch_database():
    db=Mock()
    sessions=Sessions(db)
    for value in ("bad",True,bytes(43)):
        with pytest.raises(ValueError):sessions.revoke_user(1,except_token=value)
    db.transaction.assert_not_called()
