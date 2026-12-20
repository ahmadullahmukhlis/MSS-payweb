from datetime import datetime, timedelta, timezone
import pytest
from pyweb.cache_negative_entry_policy import NegativeEntry

def test_negative_roundtrip():
    value=NegativeEntry.create("not_found",datetime.now(timezone.utc),timedelta(seconds=5))
    assert NegativeEntry.from_dict(value.as_dict())==value
    with pytest.raises(ValueError):
        NegativeEntry.from_dict({"reason":"not_found","expires_at":"2026-01-01"})
