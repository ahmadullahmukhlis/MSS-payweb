import pytest
from unittest.mock import Mock
from pyweb.redis_queue_inventory import authorized_inventory
from pyweb.redis_job_queue import RedisQueue

@pytest.mark.parametrize("options",[{"offset":-1},{"limit":101},{"unknown":True}])
def test_preflight(options):
    queue=object.__new__(RedisQueue)
    policy=Mock(return_value=True)
    with pytest.raises(ValueError):authorized_inventory(queue,"actor",policy,**options)
    policy.assert_not_called()
