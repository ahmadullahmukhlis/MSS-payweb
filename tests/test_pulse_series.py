import pytest
from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.pulse_series import series
def test_empty_buckets_and_invalid_windows():
    db=Database("sqlite://");RequestEntry.__table__.create(db.engine)
    try:
        points=series(db,minutes=15,bucket_minutes=5,now=1000)
        assert [p["start"] for p in points]==[300,600,900]
        assert all(p["requests"]==0 for p in points)
        with pytest.raises(ValueError):series(db,minutes=7,bucket_minutes=5)
    finally:db.engine.dispose()
