import pytest
from pyweb.scheduler_deterministic_jitter import jittered_slot

def test_jitter():
    value=jittered_slot("daily",100,30)
    assert 100<=value<130
    assert jittered_slot("daily",100,30)==value
    with pytest.raises(ValueError):jittered_slot("daily",100,0)
