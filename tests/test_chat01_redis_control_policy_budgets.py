import pytest
from pyweb.horizon_redis_controls import redis_controls_router
@pytest.mark.parametrize("options",[{"max_recovery":0},{"max_purge":1001},{"max_retry_delay":-1},{"min_retention":True}])
def test_policy(options):
    with pytest.raises(ValueError):redis_controls_router(None,None,None,**options)
