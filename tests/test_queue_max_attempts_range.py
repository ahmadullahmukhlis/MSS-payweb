import pytest
from pyweb.queue import Queue

@pytest.mark.parametrize("kwargs",[{"max_attempts":2**31},{"lease_seconds":2**31}])
def test_out_of_range_queue_configuration(kwargs):
    with pytest.raises(ValueError,match="Invalid queue settings"):
        Queue(None,**kwargs)
