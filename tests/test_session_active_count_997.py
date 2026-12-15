import pytest
from unittest.mock import MagicMock
from pyweb.security import Sessions

def test_active_count_uses_owner_and_expiry(monkeypatch):
    monkeypatch.setattr("pyweb.security.time.time",lambda:123)
    db=MagicMock()
    s=db.transaction.return_value.__enter__.return_value
    s.scalar.return_value=2
    assert Sessions(db).active_count(7)==2
    stmt=s.scalar.call_args.args[0]
    assert "user_id" in str(stmt) and "expires >" in str(stmt)
    assert set(stmt.compile().params.values())=={7,123}
    with pytest.raises(ValueError):Sessions(db).active_count(True)
