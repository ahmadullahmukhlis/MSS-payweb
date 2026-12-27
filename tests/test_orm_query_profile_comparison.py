import pytest
from pyweb.orm_tools import QueryProfile, compare_query_profiles

def test_profile_comparison():
    baseline = QueryProfile(count=4, failed=0, total_ms=10, slow=1)
    candidate = QueryProfile(count=5, failed=0, total_ms=12, slow=1)
    assert compare_query_profiles(baseline,candidate)["regressions"] == ("count","total_ms")
    assert compare_query_profiles(baseline,candidate,max_extra_queries=1,max_extra_ms=2)["ready"]
    assert compare_query_profiles(candidate,baseline)["ready"]

def test_failure_regression():
    assert compare_query_profiles(QueryProfile(count=2),QueryProfile(count=2,failed=1))["regressions"] == ("failed",)

@pytest.mark.parametrize("options", [{"max_extra_queries":True},{"max_extra_ms":float("nan")},{"max_extra_ms":-1}])
def test_invalid_options(options):
    with pytest.raises(ValueError):
        compare_query_profiles(QueryProfile(),QueryProfile(),**options)
