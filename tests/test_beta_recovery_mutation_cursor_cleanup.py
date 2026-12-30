import pytest
from pyweb.recovery import RecoveryCodes


@pytest.mark.parametrize("count",[0,1,2])
def test_recovery_mutations_close_cursor_and_preserve_rowcounts(count):
    class Result:
        closed=False
        rowcount=count
        def close(self):self.closed=True
    class Session:
        def execute(self,statement):
            self.result=Result()
            return self.result
    session=Session()
    code="a"*32
    assert RecoveryCodes.consume(session,1,code)==(count==1)
    assert session.result.closed
    assert RecoveryCodes.revoke_all(session,1,confirmed=True)==count
    assert session.result.closed
    assert RecoveryCodes.revoke_selected(session,1,[code],confirmed=True)==count
    assert session.result.closed
