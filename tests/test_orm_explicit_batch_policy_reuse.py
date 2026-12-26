from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_explicit_column_updates import patch_validate_batch

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="patch_reusable_fields"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_reusable_inventory():
    first,second=Item(name="a"),Item(name="b")
    result=patch_validate_batch([(first,{"name":"x"}),(second,{"name":"y"})],allowed=iter(["name"]))
    assert result==((first,{"name":"x"}),(second,{"name":"y"}))
    assert first.name=="a" and second.name=="b"
