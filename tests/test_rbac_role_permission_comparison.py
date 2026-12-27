from contextlib import contextmanager
from pyweb.authorization import Authorization
def test_role_comparison():
    class S:
        def get(self,*a):return True
        def execute(self,*a):return self
        def all(self):return [("a","read"),("b","read"),("b","write")]
    class DB:
        @contextmanager
        def transaction(self):yield S()
    assert Authorization(DB()).compare_role_permissions("a","b")=={"shared":("read",),"left_only":(),"right_only":("write",)}
