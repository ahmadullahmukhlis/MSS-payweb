import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_column_validation import model_validate_batch

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="validation_frozen_fields"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_generator_policy():
    rows=[{"name":"a"},{"name":"b"}]
    assert model_validate_batch(Item,rows,allowed=iter(["name"]),required=iter(["name"]))==tuple(rows)
    with pytest.raises(ValueError):model_validate_batch(Item,[],allowed=["unknown"])
    with pytest.raises(ValueError):model_validate_batch(Item,[],allowed=["name"],required=["id"])
