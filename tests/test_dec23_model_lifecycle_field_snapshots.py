import pytest
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, Session, mapped_column
from pyweb.database import Model
from pyweb import model_lifecycle as m


class LifecycleExample(Model):
    __tablename__ = "dec23_lifecycle_example"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)


def test_model_state_and_snapshots():
    engine = create_engine("sqlite://")
    try:
        LifecycleExample.__table__.create(engine)
        with Session(engine) as session:
            item = LifecycleExample(id=1, name="original", status="ready")
            assert m.lifecycle_state(item) == "transient"
            session.add(item)
            assert m.lifecycle_state(item) == "pending"
            session.flush()
            assert m.lifecycle_state(item) == "persistent"
            assert m.persistent_identity_dict(item) == {"id": 1}
            assert m.loaded_snapshot(item, ["name"]) == {"name": "original"}
            assert m.require_loaded_fields(item, ["name"]) is item
            assert m.compare_loaded_snapshot(item, {"name":"original"}) == ()
            assert m.fill_if_unchanged(item, {"name":"original"}, {"name":"updated"}, allowed=["name"])
            assert not m.fill_if_unchanged(item, {"name":"original"}, {"name":"ignored"}, allowed=["name"])
            assert m.loaded_field_changes(item, ["name","status"]) == ("name",)
            assert m.selected_history(item, ["name"])["name"]["added"] == ("updated",)
            with pytest.raises(ValueError):
                m.expire_fields(item, session, ["name"])
            session.flush()
            assert m.expire_fields(item, session, ["name"]) is item
            with pytest.raises(ValueError):
                m.loaded_snapshot(item, ["name"])
            assert m.refresh_fields(item, session, ["name"]) is item
            assert item.name == "updated"
            session.expunge(item)
            assert m.lifecycle_state(item) == "detached"
    finally:
        engine.dispose()
