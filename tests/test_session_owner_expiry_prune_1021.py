from unittest.mock import MagicMock
import pytest
from pyweb.security import Sessions

def test_prune_user_has_both_predicates(monkeypatch):
    monkeypatch.setattr("pyweb.security.time.time",lambda:123)
    db=MagicMock()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=2
    assert Sessions(db).prune_user(7)==2
    stmt=session.execute.call_args.args[0]
    assert set(stmt.compile().params.values())=={7,123}
    assert "user_id =" in str(stmt) and "expires <=" in str(stmt)
    with pytest.raises(ValueError):Sessions(db).prune_user(True)
