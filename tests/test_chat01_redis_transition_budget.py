import pytest
from pyweb.redis_queue_bulk_transitions import _plan
@pytest.mark.parametrize("options",[{"maximum_retry_delay":-1},{"maximum_cancellations":101},{"maximum_retries":True}])
def test_invalid_budget(options):
    with pytest.raises(ValueError):_plan(None,[],**options)
