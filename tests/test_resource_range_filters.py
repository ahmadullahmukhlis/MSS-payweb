from datetime import date
from decimal import Decimal
from fastapi import HTTPException
from starlette.datastructures import QueryParams
from sqlalchemy import create_engine,Numeric
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.resource_tables import TableContract
import pytest

class RangeTestProduct(Model):
    __tablename__="test_range_package_product"
    id:Mapped[int]=mapped_column(primary_key=True)
    price:Mapped[Decimal]=mapped_column(Numeric(10,2))
    day:Mapped[date]
    owner:Mapped[int]

def test_typed_ranges_preserve_scope():
    engine=create_engine("sqlite://")
    RangeTestProduct.__table__.create(engine)
    contract=TableContract(fields=("id","price","day"),writable=(),searchable=(),sortable=("id","price"),filters=(("price","decimal_range"),("day","date_range")))
    with Session(engine) as s:
        s.add_all([RangeTestProduct(price=10,day=date(2026,1,1),owner=1),RangeTestProduct(price=20,day=date(2026,2,1),owner=1),RangeTestProduct(price=10,day=date(2026,1,1),owner=2)])
        s.commit()
        q=RangeTestProduct.query(s).where("owner",1)
        assert contract.list(q,QueryParams({"filter_price":"10..15"}))["total"]==1
        assert contract.list(q,QueryParams({"filter_price":"..15"}))["total"]==1
        assert contract.list(q,QueryParams({"filter_day":"2026-02-01.."}))["total"]==1
        for value in ("20..10","NaN..20","..","1..2..3"):
            with pytest.raises(HTTPException) as err:contract.list(q,QueryParams({"filter_price":value}))
            assert err.value.status_code==422
    engine.dispose()
