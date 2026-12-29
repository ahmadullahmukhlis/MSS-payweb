import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.model_lifecycle import first_or_new, replicate, loaded_snapshot


class BetaCreationValidationRecord(Model):
    __tablename__ = "beta_creation_validation_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


def test_falsey_invalid_defaults_and_overrides_are_not_silently_accepted():
    db = Database("sqlite://")
    model = BetaCreationValidationRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            for invalid in ([], "", False, 0):
                with pytest.raises(ValueError, match="Invalid fields"):
                    first_or_new(model, session, {"name": "x"}, invalid, allowed=("name",))
                with pytest.raises(ValueError, match="Invalid fields"):
                    replicate(model(name="x"), allowed=("name",), overrides=invalid)
            assert first_or_new(model, session, {"name": "x"}, {}, allowed=("name",)).name == "x"
            assert replicate(model(name="x"), allowed=("name",), overrides={}).name == "x"
            with pytest.raises(ValueError, match="Expected unique selected fields"):
                loaded_snapshot(model(name="x"), [[]])
    finally:
        db.dispose()
