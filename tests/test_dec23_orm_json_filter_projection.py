import pytest
from sqlalchemy import JSON, Integer, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb import query_json as j


class JsonFilterExample(Model):
    __tablename__ = "dec23_json_filter_example"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)


def test_json_predicates_and_projections():
    engine = create_engine("sqlite://")
    try:
        JsonFilterExample.__table__.create(engine)
        with Session(engine) as session:
            session.add_all([
                JsonFilterExample(id=1, payload={"n": 1, "price": 1.5, "text": "a%_z", "flag": True}),
                JsonFilterExample(id=2, payload={"n": 2, "price": 2.5, "text": "abc_z", "flag": False}),
                JsonFilterExample(id=3, payload={"n": 3, "price": 3.5, "text": "xyz", "flag": True}),
            ])
            session.flush()
            q = JsonFilterExample.query(session)
            ids = lambda query: sorted(row.id for row in query.get())
            assert ids(j.json_integer_gt(q, "payload", ["n"], 2)) == [3]
            assert ids(j.json_integer_lt(q, "payload", ["n"], 2)) == [1]
            assert ids(j.json_number_between(q, "payload", ["price"], 2, 3)) == [2]
            assert ids(j.json_string_starts_with(q, "payload", ["text"], "a%")) == [1]
            assert ids(j.json_string_ends_with(q, "payload", ["text"], "_z")) == [1, 2]
            assert ids(j.json_string_contains(q, "payload", ["text"], "%_")) == [1]
            assert ids(j.json_integer_in(q, "payload", ["n"], [1, 3])) == [1, 3]
            assert [row.id for row in j.json_order_number(q, "payload", ["price"], descending=True).get()] == [3, 2, 1]
            assert j.json_pluck_number(q.order_by("id"), "payload", ["price"]) == [1.5, 2.5, 3.5]
            assert j.json_pluck_boolean(q.order_by("id"), "payload", ["flag"]) == [True, False, True]
            with pytest.raises(ValueError):
                j.json_number_between(q, "payload", ["price"], 0, float("nan"))
            with pytest.raises(ValueError):
                j.json_integer_in(q, "payload", ["n"], [True])
            with pytest.raises(TypeError):
                j.json_integer_gt(q, "payload", ["n"], True)
    finally:
        engine.dispose()
