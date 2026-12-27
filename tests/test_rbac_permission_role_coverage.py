import pytest
from pyweb.authorization import Authorization
from contextlib import contextmanager
def test_coverage():
    class S:
        def execute(self,*args):return self
        def all(self):return [("read","admin"),("read","editor")]
    class DB:
        @contextmanager
        def transaction(self):yield S()
    a=Authorization(DB())
    assert a.permission_role_coverage(["read","write"])=={"read":("admin","editor"),"write":()}
    with pytest.raises(ValueError):a.permission_role_coverage(["read","read"])
