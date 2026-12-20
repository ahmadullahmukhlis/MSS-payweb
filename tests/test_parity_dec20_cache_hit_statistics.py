import pytest
from pyweb.cache_hit_statistics import CacheStatistics

def test_record_and_miss_rate():
    empty = CacheStatistics()
    assert empty.miss_rate is None
    result = empty.record(hit=True).record(hit=False)
    assert result.miss_rate == 0.5
    assert empty.total == 0
    with pytest.raises(TypeError):
        empty.record(hit=1)
