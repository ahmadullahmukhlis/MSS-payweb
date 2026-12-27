import pytest
from sqlalchemy import create_engine, String
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model

class NullProfileRow(Model):
    __tablename__ = "test_null_profile_rows"
    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str | None] = mapped_column(String(50), nullable=True)
    secret: Mapped[str | None] = mapped_column(String(50), nullable=True)

def test_null_profile():
    engine = create_engine("sqlite://")
    NullProfileRow.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([NullProfileRow(label=None), NullProfileRow(label="a"), NullProfileRow(label="b")])
        session.flush()
        assert NullProfileRow.query(session).null_profile(["label","id"]) == {
            "label": {"rows":3,"null":1,"non_null":2},
            "id":{"rows":3,"null":0,"non_null":3}}
        assert NullProfileRow.query(session).where("label","a").null_profile(["label"])["label"]["rows"] == 1
        assert NullProfileRow.query(session).where("label","missing").null_profile(["label"])["label"]["null"] == 0
        with pytest.raises(ValueError):
            NullProfileRow.query(session).null_profile(["secret"])
    engine.dispose()
