import pytest
from pyweb.distributed_broadcast_payload_validation import checked_publish
def test_publish():
    calls=[]
    publish=lambda *args:calls.append(args)
    checked_publish(publish,"orders","created",{"id":1})
    assert calls==[("orders",{"event":"created","data":{"id":1}})]
    with pytest.raises(ValueError):checked_publish(publish,"orders","created",{},max_bytes=1)
    assert len(calls)==1
