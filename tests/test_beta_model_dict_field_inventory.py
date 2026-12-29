import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class BetaDictInventoryRecord(Model):
    __tablename__ = "beta_dict_inventory_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    secret: Mapped[str]


@pytest.mark.parametrize("fields", [42, "name", b"name", {"name": False}])
def test_invalid_serialization_inventory(fields):
    record = BetaDictInventoryRecord(id=1, name="Ada", secret="hidden")
    with pytest.raises(ValueError, match="Expected field inventory"):
        record.to_dict(include=fields)


def test_serialization_accepts_bounded_iterable_and_retains_hidden_fields():
    record = BetaDictInventoryRecord(id=1, name="Ada", secret="hidden")
    assert record.to_dict(include=iter(["name", "secret"])) == {"name": "Ada"}
    assert record.to_dict(include=[]) == {}
