import pytest
from pyweb.accounts import Accounts
from contextlib import contextmanager

def test_lifecycle():
    class DB:
        @contextmanager
        def transaction(self):
            class Session:
                def execute(self,stmt):
                    return [("reset-password",3,2,12345)]
            yield Session()
    report=Accounts(DB()).action_lifecycle(1)
    assert report["reset-password"]=={"active":2,"expired":1,"next_expiry":12345}
    assert report["mfa-enroll"]=={"active":0,"expired":0,"next_expiry":None}
    with pytest.raises(ValueError): Accounts(None).action_lifecycle(True)
