import pytest
from pyweb.horizon_redis_reports import validate_metrics,redis_fleet_report,COUNTS
def test_large_metric():
    row=dict.fromkeys(("timestamp_ms","oldest_due_ms",*COUNTS),0);row["timestamp_ms"]=2**53
    with pytest.raises(ValueError):validate_metrics(row)
def test_skew_budget():
    with pytest.raises(ValueError):redis_fleet_report(None,None,None,[],max_snapshot_skew_ms=-1)
