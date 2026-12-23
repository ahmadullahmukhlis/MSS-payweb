import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model

class ComparisonRow(Model):
    __tablename__ = "comparison_row_20261223"
    id: Mapped[int] = mapped_column(primary_key=True)
    score: Mapped[int]
    label: Mapped[str]

@pytest.fixture
def query():
    db = Database("sqlite://")
    ComparisonRow.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            for i, score in enumerate((5, 10, 15), 1):
                ComparisonRow.create(session, id=i, score=score, label=f"row{i}")
            yield ComparisonRow.query(session).order_by("id")
    finally:
        db.dispose()


def test_where_greater_than(query):
    assert query.where_greater_than("score", 10).pluck("id") == [3]

def test_where_greater_or_equal(query):
    assert query.where_greater_or_equal("score", 10).pluck("id") == [2, 3]

def test_where_less_than(query):
    assert query.where_less_than("score", 10).pluck("id") == [1]

def test_where_less_or_equal(query):
    assert query.where_less_or_equal("score", 10).pluck("id") == [1, 2]

def test_where_half_open(query):
    assert query.where_half_open("score", 5, 15).pluck("id") == [1, 2]

def test_where_trimmed_equal(query):
    assert query.where_trimmed_equal("label", "row2").pluck("id") == [2]

def test_where_length_equal(query):
    assert query.where_length_equal("label", 4).count() == 3

def test_bounded_get(query):
    assert len(query.bounded_get(3)) == 3

def test_first_n(query):
    assert [row.id for row in query.first_n(2)] == [1, 2]

def test_column_span(query):
    assert query.column_span("score") == (5, 15)

def test_invalid_query_budget(query):
    with pytest.raises(ValueError):
        query.bounded_get(2)
    with pytest.raises(ValueError):
        query.where_half_open("score", 15, 5)
