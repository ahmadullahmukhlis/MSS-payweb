import pytest
from pyweb.event_dispatch_report import dispatch_report
def test_dispatch_prevalidation():
    calls=[]
    with pytest.raises(ValueError):dispatch_report([("ok",calls.append),("bad",None)],1)
    assert calls==[]
    async def invalid(payload):return None
    result=dispatch_report([("async",invalid)],1)
    assert not result[0].succeeded
    assert result[0].error_type=="TypeError"
