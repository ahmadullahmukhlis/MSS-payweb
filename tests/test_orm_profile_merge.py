import pytest
from pyweb.orm_tools import QueryProfile, merge_query_profiles

def test_merge():
    a=QueryProfile(count=2,total_ms=3,slow=1)
    b=QueryProfile(count=3,failed=1,total_ms=4)
    assert merge_query_profiles([a,b]) == QueryProfile(count=5,failed=1,total_ms=7,slow=1)
    assert a.count==2
    assert merge_query_profiles([])==QueryProfile()

def test_invalid_profile():
    with pytest.raises(ValueError):
        merge_query_profiles([QueryProfile(count=0,failed=1)])
