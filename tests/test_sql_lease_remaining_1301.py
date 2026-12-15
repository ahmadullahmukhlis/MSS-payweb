from unittest.mock import MagicMock
import pytest
from pyweb.distributed import Leases

def test_lease_ttl_is_owner_scoped(monkeypatch):
    db=MagicMock()
    leases=Leases(db)
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:100.5)
    with pytest.raises(ValueError):leases.ttl("key","")
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.scalar.side_effect=[105,None,100]
    assert leases.ttl("key","owner")==4.5
    assert leases.ttl("key","other") is None
    assert leases.ttl("key","owner") is None
    assert "owner" in session.scalar.call_args.args[0].compile().params.values()
