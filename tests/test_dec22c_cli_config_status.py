from datetime import datetime,timezone
import pytest
from pyweb.cli_config_status import (cache_metadata_age,cache_freshness_policy,cache_metadata_compare,cache_metadata_snapshot,cache_snapshot_digest,cache_freshness_require,cache_fleet_status,cache_fleet_readiness,cache_fleet_summary,cache_freshness_exit_code)
NOW=datetime(2026,1,1,tzinfo=timezone.utc)
GOOD={"status":"cached","modified_utc":NOW.isoformat(),"owner_only":True,"newer_source_files":False}

def test_age():
    assert cache_metadata_age(GOOD,NOW)==0

def test_policy():
    assert cache_freshness_policy(GOOD,NOW)["ready"]

def test_compare():
    assert cache_metadata_compare({},{"status":"cached"})=={"status":(None,"cached")}

def test_snapshot():
    assert "secret" not in cache_metadata_snapshot({"secret":"value","status":"cached"})

def test_digest():
    assert len(cache_snapshot_digest(GOOD))==64

def test_require():
    with pytest.raises(ValueError):
        cache_freshness_require({},NOW)

def test_fleet(tmp_path):
    assert str(tmp_path) in cache_fleet_status([tmp_path])

def test_readiness():
    assert cache_fleet_readiness({"a":GOOD},NOW)["a"]["ready"]

def test_summary():
    assert cache_fleet_summary({"a":{}},NOW)["blocked"]==("a",)

def test_exit():
    assert cache_freshness_exit_code(GOOD,NOW)==0
