from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from pyweb.scheduler_bounded_jitter import jitter_capacity_offsets

def test_fold_elapsed_seconds():
    zone=ZoneInfo("America/New_York")
    start=datetime(2026,11,1,1,30,tzinfo=zone,fold=0)
    end=datetime(2026,11,1,1,30,tzinfo=zone,fold=1)
    assert jitter_capacity_offsets({"scheduled":{"task":end}},start)=={"task":3600}
    with pytest.raises(ValueError):jitter_capacity_offsets({"scheduled":{}},datetime(2026,1,1))
