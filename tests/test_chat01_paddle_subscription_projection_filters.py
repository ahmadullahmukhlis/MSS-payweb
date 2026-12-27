from contextlib import contextmanager
import pytest
from pyweb.paddle_subscriptions import PaddleSubscriptions

customer="ctm_"+"a"*26
class DB:
    @contextmanager
    def transaction(self):yield self
    def scalar(self,stmt):
        self.stmt=stmt
        return None
    def scalars(self,stmt):
        self.stmt=stmt
        return []

@pytest.mark.parametrize("options",[{"after":None},{"status":"bad"},{"observed_after":True}])
def test_invalid_page(options):
    with pytest.raises(ValueError):PaddleSubscriptions(None,b"x").page(customer,**options)

def test_scope():
    db=DB()
    service=PaddleSubscriptions(db,b"x")
    assert service.page(customer,status="active",observed_after=10)=={"data":[],"next_after":None}
    assert customer in db.stmt.compile().params.values()
    assert service.get(customer,"sub_"+"b"*26) is None
    assert customer in db.stmt.compile().params.values()
    service.count(customer,status="active")
    assert "active" in db.stmt.compile().params.values()
