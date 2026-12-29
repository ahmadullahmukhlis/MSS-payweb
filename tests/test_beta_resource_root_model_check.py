import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.model_serialization import resource_collection


class BetaResourceDeclared(Model):
    __tablename__ = "beta_resource_declared"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class BetaResourceUnexpected(Model):
    __tablename__ = "beta_resource_unexpected"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_resource_collection_rejects_mixed_model_types():
    expected = BetaResourceDeclared(id=1, name="visible")
    unexpected = BetaResourceUnexpected(id=2, name="other model")
    assert resource_collection([expected], model=BetaResourceDeclared, fields=["id", "name"]) == [
        {"id": 1, "name": "visible"}
    ]
    with pytest.raises(ValueError, match="does not match declared model"):
        resource_collection([expected, unexpected], model=BetaResourceDeclared, fields=["id", "name"])
    assert resource_collection([], model=BetaResourceDeclared, fields=["id"]) == []
