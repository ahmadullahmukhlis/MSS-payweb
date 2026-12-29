import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.model_lifecycle import fill_if_unchanged


class BetaConditionalFillRecord(Model):
    __tablename__ = "beta_conditional_fill_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_conditional_fill_validates_authorization_even_on_mismatch():
    record = BetaConditionalFillRecord(id=1, name="current")
    expected = {"name": "old"}
    with pytest.raises(ValueError, match="Invalid fields"):
        fill_if_unchanged(record, expected, {"name": "new"}, allowed=[])
    with pytest.raises(ValueError, match="Protected fields"):
        fill_if_unchanged(record, expected, {"id": 2}, allowed=["id"])
    assert not fill_if_unchanged(record, expected, {"name": "new"}, allowed=["name"])
    assert record.name == "current"
    assert fill_if_unchanged(record, {"name": "current"}, {"name": "new"}, allowed=iter(["name"]))
    assert record.name == "new"
    assert record.id == 1
