from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from pyweb.paddle_payments import Payments

customer="ctm_"+"a"*26
class DB:
    @contextmanager
    def transaction(self):yield self
    def scalars(self,stmt):
        self.stmt=stmt
        return self
    def all(self):
        return [SimpleNamespace(id="txn_"+c*26,status="paid",currency="USD",total_minor=1) for c in "ab"]

def test_page():
    db=DB()
    result=Payments(db,b"secret").page(customer,limit=1,status="paid",currency="USD")
    assert len(result["data"])==1
    assert result["next_after"]==result["data"][0]["id"]
    assert customer in db.stmt.compile().params.values()

@pytest.mark.parametrize("opts",[{"limit":0},{"after":"bad"},{"status":"unknown"},{"currency":"usd"}])
def test_options(opts):
    with pytest.raises(ValueError):Payments(None,b"secret").page(customer,**opts)
