import pytest
from pyweb.orm_tools import QueryProfile,query_profile_budget

def test_query_budget():
    profile=QueryProfile(count=5,failed=1,slow=2,total_ms=100)
    report=query_profile_budget(profile,max_queries=4,max_slow=1,max_total_ms=100)
    assert report["exceeded"]==("count","failed","slow")
    assert query_profile_budget(profile,max_queries=5,max_failed=1,max_slow=2)["ready"]
    with pytest.raises(ValueError):query_profile_budget(profile,max_queries=True)
    with pytest.raises(ValueError):query_profile_budget(QueryProfile(count=0,failed=1),max_queries=1)
