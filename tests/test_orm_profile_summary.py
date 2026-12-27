import pytest
from pyweb.orm_tools import QueryProfile, query_profile_summary

def test_summary():
    assert query_profile_summary(QueryProfile(count=4,failed=1,slow=2,total_ms=20)) == {
        "queries":4,"average_ms":5,"failure_rate":0.25,"slow_rate":0.5}
    assert query_profile_summary(QueryProfile())["average_ms"] == 0

def test_invalid():
    with pytest.raises(ValueError):
        query_profile_summary(QueryProfile(count=1,failed=2))
