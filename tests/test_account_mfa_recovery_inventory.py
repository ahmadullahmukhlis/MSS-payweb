import pytest
from contextlib import contextmanager
from pyweb.accounts import Accounts

def test_recovery_inventory_disabled():
    class DB:
        @contextmanager
        def transaction(self):
            class S:
                def get(self,*args):return None
            yield S()
    assert Accounts(DB()).recovery_inventory(1)=={"enabled":False,"remaining":0}
    with pytest.raises(ValueError):Accounts(None).recovery_inventory(True)
