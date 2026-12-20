import pytest
from pyweb.event_consumer_checkpoint import ConsumerCheckpoint

def test_contiguous_checkpoint():
    checkpoint=ConsumerCheckpoint("orders",2)
    assert checkpoint.acknowledge(2) is checkpoint
    assert checkpoint.acknowledge(3).offset==3
    with pytest.raises(ValueError):checkpoint.acknowledge(4)
    assert ConsumerCheckpoint.from_dict(checkpoint.as_dict())==checkpoint
