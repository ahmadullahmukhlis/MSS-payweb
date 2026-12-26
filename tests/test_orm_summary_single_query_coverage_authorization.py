from types import SimpleNamespace
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb import orm_scoped_aggregate_summary as summary
import pytest

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="coverage_auth_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    amount:Mapped[int]

def test_threshold_snapshot(monkeypatch):
    query=SimpleNamespace(model=Item)
    thresholds={"amount":.9}
    monkeypatch.setattr(summary,"summarize_require_coverage",lambda q,values:values)
    def authorize(actor,key):
        thresholds["amount"]=0
        return True
    assert summary.summarize_authorized_coverage(query,thresholds,actor="owner",authorize=authorize)=={"amount":.9}
    with pytest.raises(PermissionError):summary.summarize_authorized_coverage(query,thresholds,actor="guest",authorize=lambda *args:False)
