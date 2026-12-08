import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_explicit_column_updates import apply_patch

class Base(DeclarativeBase):pass
class Record(Base):
    __tablename__="patch_record"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    note:Mapped[str|None]

def test_patch():
    row=Record(id=1,name="old",note="note")
    apply_patch(row,{"name":"new","note":None},allowed=["name","note"],nullable=["note"])
    assert row.name=="new" and row.note is None
    with pytest.raises(ValueError):apply_patch(row,{"name":"bad","id":2},allowed=["name"])
    assert row.name=="new" and row.id==1
