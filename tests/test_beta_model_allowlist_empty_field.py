import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.model_lifecycle import fill,replicate


class BetaNamedAllowlistRecord(Model):
    __tablename__="beta_named_allowlist_record"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


def test_invalid_allowlist_is_rejected_even_for_unused_fields():
    record=BetaNamedAllowlistRecord(id=1,name="Ada")
    for allowed in (["name",""],[""],["name",None]):
        with pytest.raises(ValueError,match="Invalid allowed fields"):
            fill(record,{"name":"Bob"},allowed=allowed)
        assert record.name=="Ada"
    with pytest.raises(ValueError,match="Invalid replication fields"):
        replicate(record,allowed=["name",""])
    assert fill(record,{},allowed=[]) is record
    assert fill(record,{"name":"Bob"},allowed=iter(["name"])) is record
    assert record.name=="Bob"
