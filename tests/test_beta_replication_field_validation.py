import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model
from pyweb.model_lifecycle import replicate


class BetaReplicaFieldRecord(Model):
    __tablename__ = "beta_replica_field_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


@pytest.mark.parametrize("fields", [None, 42, {"name": True}, "name", ["name", "name"], [[]]])
def test_invalid_replication_inventory(fields):
    with pytest.raises(ValueError, match="Invalid replication fields"):
        replicate(BetaReplicaFieldRecord(name="original"), allowed=fields)


def test_replication_generator_and_override():
    original = BetaReplicaFieldRecord(id=7, name="original")
    copy = replicate(original, allowed=(key for key in ["name"]), overrides={"name": "copy"})
    assert copy.name == "copy"
    assert copy.id is None
    assert original.name == "original"
