import pytest
from itertools import repeat
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model

class Record(Model):
    __tablename__="replication_mutable_fields"
    id:Mapped[int]=mapped_column(primary_key=True)
    data:Mapped[dict]=mapped_column(JSON)

def test_replication_isolation():
    source=Record(id=1,data={"items":[1]})
    clone=source.replicate(allowed=["data"])
    clone.data["items"].append(2)
    assert source.data=={"items":[1]}
    assert clone.id is None
    for fields in ("data",repeat("data"),["id"],["data","data"]):
        with pytest.raises(ValueError):source.replicate(allowed=fields)
