import pytest
from pyweb.event_consumer_checkpoint import ConsumerCheckpoint
def test_checkpoint():
    c=ConsumerCheckpoint("billing")
    assert c.offset==0
    assert not c.includes(1)
    assert c.advance(3).includes(3)
    assert c.advance(3).advance(3).offset==3
    with pytest.raises(ValueError): c.advance(3).advance(2)
    with pytest.raises(ValueError): ConsumerCheckpoint("",0)
