from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model

class LifecyclePublicRecord(Model):
    __tablename__ = "lifecycle_public_api_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str] = mapped_column(String)

def test_public_lifecycle():
    engine = create_engine("sqlite://")
    try:
        LifecyclePublicRecord.__table__.create(engine)
        with Session(engine) as session:
            row = LifecyclePublicRecord(label="original")
            assert row.identity() is None
            assert row.is_transient()
            session.add(row)
            assert row.is_pending()
            session.flush()
            assert row.is_persistent()
            assert row.identity() == (row.id,)
            assert "label" in row.loaded_fields()
            row.label = "changed"
            assert row.changed_fields() == ("label",)
            assert row.field_history("label")["added"] == ("changed",)
            session.flush()
            session.expire(row, ["label"])
            assert "label" in row.unloaded_fields()
            session.expunge(row)
            assert row.is_detached()
            session.add(row)
            session.delete(row)
            assert row.is_deleted()
    finally:
        engine.dispose()
