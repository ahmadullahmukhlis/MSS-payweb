import json
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class SerializationExample(EloquentModel):
    __tablename__ = "eloquent_safe_serialization_examples"
    __fillable__ = ("name", "password", "amount", "created_at", "internal")
    __hidden__ = ("internal",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    password: Mapped[str]
    amount: Mapped[Decimal]
    created_at: Mapped[datetime]
    internal: Mapped[str]


def test_public_and_internal_serialization():
    db = Database("sqlite:///:memory:")
    try:
        Model.metadata.create_all(db.engine, tables=[SerializationExample.__table__])
        with Eloquent.transaction(db) as session:
            item = SerializationExample.create(name="a", password="private",
                amount=Decimal("12.50"), created_at=datetime(2026, 1, 1), internal="hidden")
            payload = json.loads(item.to_json())
            assert payload["name"] == "a"
            assert Decimal(payload["amount"]) == Decimal("12.50")
            assert payload["created_at"] == "2026-01-01T00:00:00"
            assert "password" not in payload and "internal" not in payload
            assert item.attributes_to_dict(include=["name", "password"]) == {"name": "a"}
            assert item.get_attributes()["password"] == "private"
            session.expire(item, ["name"])
            assert "name" not in item.attributes_to_dict()
            assert "name" not in item.get_attributes()
            with pytest.raises(ValueError):
                item.attributes_to_dict(include=["unknown"])
            with pytest.raises(ValueError):
                item.attributes_to_dict(include="name")
    finally:
        db.dispose()
