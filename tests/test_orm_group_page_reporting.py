"""Grouped aggregate reporting against a real SQLite database."""
import pytest
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, select
from sqlalchemy.orm import Session

from pyweb.orm_query_aggregate_columns import aggregate_group_page


@pytest.fixture
def report():
    engine = create_engine("sqlite://")
    meta = MetaData()
    sales = Table("sales", meta, Column("region", String), Column("amount", Integer))
    meta.create_all(engine)
    try:
        with Session(engine) as session:
            session.execute(sales.insert(), [
                {"region": "A", "amount": 2}, {"region": "A", "amount": 3},
                {"region": "B", "amount": 5}, {"region": "C", "amount": 8},
                {"region": None, "amount": 1},
            ])
            def run(**options):
                return aggregate_group_page(
                    session, select(sales), ["region"],
                    {"revenue": ("amount", "sum"), "transactions": ("amount", "count")},
                    **options,
                )
            yield run
    finally:
        engine.dispose()


def test_descending_and_stable_ties(report):
    result = report(order=[("revenue", "desc")], per_page=2)
    assert [row["region"] for row in result["data"]] == ["C", "A"]
    assert result["total"] == 4
    assert result["last_page"] == 2
    assert result["has_next"] and not result["has_previous"]
    second = report(order=[("revenue", "desc")], per_page=2, page=2)
    assert [row["region"] for row in second["data"]] == ["B", None]
    assert second["has_previous"] and not second["has_next"]


def test_inclusive_bounds(report):
    result = report(bounds={"revenue": (5, 5), "transactions": (2, None)})
    assert result["total"] == 1
    assert result["data"] == [{"region": "A", "revenue": 5, "transactions": 2}]


def test_upper_only(report):
    assert report(bounds={"revenue": (None, 1)})["data"][0]["region"] is None


def test_portable_null_ordering(report):
    assert report(nulls="first")["data"][0]["region"] is None
    assert report(nulls="last")["data"][-1]["region"] is None


def test_ascending_order(report):
    assert [row["revenue"] for row in report(order=[("revenue", "asc")])["data"]] == [1, 5, 5, 8]


def test_empty_pages(report):
    empty = report(bounds={"revenue": (100, None)})
    assert empty["data"] == [] and empty["total"] == 0 and empty["last_page"] == 1
    assert report(page=9, per_page=2)["data"] == []


@pytest.mark.parametrize("options", [
    {"page": True}, {"page": 0}, {"per_page": 1001}, {"page": 1000002, "per_page": 1},
    {"nulls": "other"}, {"order": [("missing", "asc")]},
    {"order": [("region", "asc"), ("region", "desc")]},
    {"order": [("region", "unsafe")]}, {"bounds": {"missing": (1, 2)}},
    {"bounds": {"revenue": (3, 2)}}, {"bounds": {"revenue": (1,)}},
])
def test_invalid_options(report, options):
    with pytest.raises(ValueError):
        report(**options)
