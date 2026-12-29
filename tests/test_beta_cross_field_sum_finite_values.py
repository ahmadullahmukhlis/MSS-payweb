import pytest
from pyweb.validation import cross_field_sum_limit, cross_field_errors


def test_sum_limit_supports_large_integers_and_rejects_nonfinite_totals():
    large = 10**1000
    rule = {"sum": cross_field_sum_limit(["a", "b"], large)}
    assert cross_field_errors({"a": large - 1, "b": 1}, rule) == {}
    for a,b in ((large, 1), (large, 1.0), (-1e308, -1e308), (float("nan"), 1), (True, 1)):
        assert cross_field_errors({"a": a, "b": b}, rule) == {"a": ["Combined value exceeds limit"]}
    for maximum in (float("inf"), float("nan"), True, None):
        with pytest.raises(ValueError, match="Invalid maximum"):
            cross_field_sum_limit(["a","b"], maximum)
