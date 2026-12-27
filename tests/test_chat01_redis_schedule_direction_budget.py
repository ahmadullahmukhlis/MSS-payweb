import pytest
from pyweb.redis_queue_schedule import _plan
def test_bad_direction():
    with pytest.raises(ValueError):_plan(None,[],1,1,"bad")
