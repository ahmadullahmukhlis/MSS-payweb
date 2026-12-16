from unittest.mock import MagicMock
from pyweb.distributed import SharedRateLimiter,RateWindow

def test_shared_remaining_is_read_only(monkeypatch):
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:120)
    db=MagicMock()
    session=db.transaction.return_value.__enter__.return_value
    limiter=SharedRateLimiter(db,limit=5,seconds=60)
    session.get.return_value=None
    assert limiter.remaining("key")==5
    session.get.return_value=RateWindow(hits=3)
    assert limiter.remaining("key")==2
    session.get.assert_called_with(RateWindow,limiter._identifier("key",2))
    session.execute.assert_not_called()
    session.add.assert_not_called()
