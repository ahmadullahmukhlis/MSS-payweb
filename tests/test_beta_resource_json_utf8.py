import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.model_serialization import resource_json


class BetaUtf8Resource(Model):
    __tablename__ = "beta_utf8_resource"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_resource_json_rejects_unpaired_surrogate():
    row = BetaUtf8Resource(id=1, name="\ud800")
    with pytest.raises(UnicodeError):
        resource_json(row, fields=["name"])


def test_resource_json_preserves_valid_unicode():
    row = BetaUtf8Resource(id=1, name="سلام")
    assert "سلام" in resource_json(row, fields=["name"])
