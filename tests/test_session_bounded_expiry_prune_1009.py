from unittest.mock import MagicMock
import pytest
from pyweb.security import Sessions

def test_bounded_cleanup_rechecks_expiry(monkeypatch):
    monkeypatch.setattr("pyweb.security.time.time",lambda:100)
    db=MagicMock()
    s=db.transaction.return_value.__enter__.return_value
    s.scalars.return_value=["a","b"]
    s.execute.return_value.rowcount=1
    assert Sessions(db).prune_batch(limit=1)=={"removed":1,"more":True}
    stmt=s.execute.call_args.args[0]
    assert "expires <=" in str(stmt)
    assert ["a"] in stmt.compile().params.values()
    with pytest.raises(ValueError):Sessions(db).prune_batch(limit=True)
