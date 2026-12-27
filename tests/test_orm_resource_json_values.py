import json
from datetime import date
from decimal import Decimal
from uuid import UUID
import pytest
from sqlalchemy import Integer,String,Date,Numeric,Uuid
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.model_serialization import resource_json

class JsonResourceRecord(Model):
    __tablename__="orm_json_resource_values"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    amount:Mapped[Decimal]=mapped_column(Numeric(20,4))
    day:Mapped[date]=mapped_column(Date)
    token:Mapped[UUID]=mapped_column(Uuid)
    secret:Mapped[str]=mapped_column(String)

def test_json_resource():
    token=UUID("12345678-1234-5678-1234-567812345678")
    row=JsonResourceRecord(id=1,amount=Decimal("123.4500"),day=date(2025,1,2),token=token,secret="hidden")
    fields=["id","amount","day","token","secret"]
    assert json.loads(resource_json(row,fields=fields))=={"id":1,"amount":"123.4500","day":"2025-01-02","token":str(token)}
    row.amount=Decimal("NaN")
    with pytest.raises(ValueError):resource_json(row,fields=["amount"])
    row.amount=object()
    with pytest.raises(TypeError):resource_json(row,fields=["amount"])
