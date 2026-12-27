from contextlib import contextmanager
import pytest
from pyweb.nightwatch import Policy,evaluate

class DB:
    @contextmanager
    def transaction(self):
        yield self
    def execute(self,stmt):
        self.statement=stmt
        return self
    def one(self):
        return (10,0,0,2)

def test_incomplete_alert():
    result=evaluate(DB(),now=100,policy=Policy(minimum=1,max_incomplete_basis_points=1000))
    assert result["incomplete_basis_points"]==2000
    assert "incomplete-rate" in result["alerts"]

def test_default_no_alert():
    assert "incomplete-rate" not in evaluate(DB(),now=100,policy=Policy(minimum=1))["alerts"]

def test_scope():
    db=DB()
    evaluate(db,now=100,route="/orders",method="GET")
    assert "/orders" in db.statement.compile().params.values()
    assert "GET" in db.statement.compile().params.values()

@pytest.mark.parametrize("opts",[{"route":[]},{"method":"get"},{"now":2**63}])
def test_invalid(opts):
    with pytest.raises(ValueError):evaluate(None,**opts)

def test_policy():
    with pytest.raises(ValueError):Policy(max_incomplete_basis_points=10001)
