import time
from types import SimpleNamespace
import pytest
from pyweb.accounts import Accounts


@pytest.mark.parametrize("locked,removed,expected",[(0,0,"Invalid or expired action"),(1,0,"Action already used"),(1,1,None)])
def test_account_consume_closes_mutation_results(locked,removed,expected):
    results=[]
    class Result:
        def __init__(self,count):
            self.rowcount=count
            self.closed=False
        def close(self):
            self.closed=True
    class Session:
        def execute(self,statement):
            assert all(result.closed for result in results)
            result=Result(locked if not results else removed)
            results.append(result)
            return result
        def get(self,*args,**kwargs):
            assert all(result.closed for result in results)
            return SimpleNamespace(digest="digest",purpose="verify-email",expires=int(time.time())+60,user_id=7)
    session=Session()
    if expected:
        with pytest.raises(ValueError,match=expected):
            Accounts.consume(object(),session,"x"*43,"verify-email")
    else:
        assert Accounts.consume(object(),session,"x"*43,"verify-email")==7
    assert all(result.closed for result in results)
