from unittest.mock import Mock
from pyweb.distributed import SharedRateLimiter

def test_retry_after_tracks_window_boundary(monkeypatch):
    db=Mock()
    limiter=SharedRateLimiter(db,seconds=60)
    for now,expected in [(120,60),(150.5,30),(179.99,1),(180,60)]:
        monkeypatch.setattr("pyweb.distributed.time.time",lambda:now)
        assert limiter.retry_after()==expected
    db.transaction.assert_not_called()
