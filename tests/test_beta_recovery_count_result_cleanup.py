import pytest
from pyweb.recovery import RecoveryCodes


@pytest.mark.parametrize("broken",[False,True])
def test_recovery_inventory_closes_result(broken):
    class Result:
        closed=False
        def __iter__(self):
            yield 1,3
            if broken:raise RuntimeError("read failed")
        def close(self):self.closed=True
    result=Result()
    class Session:
        def execute(self,statement):return result
    if broken:
        with pytest.raises(RuntimeError,match="read failed"):
            RecoveryCodes.counts(Session(),[1,2])
    else:
        assert RecoveryCodes.counts(Session(),[1,2])=={1:3,2:0}
    assert result.closed
