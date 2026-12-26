import pytest
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel
from pyweb.relation_stats import RelationStat


class QueryParent(EloquentModel):
    __tablename__ = "eloquent_relation_query_parent"
    __fillable__ = ("name",)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    children: Mapped[list["QueryChild"]] = relationship(back_populates="parent")

    @classmethod
    def scope_named(cls, query, name):
        return query.where("name", name)


class QueryChild(EloquentModel):
    __tablename__ = "eloquent_relation_query_child"
    __fillable__ = ("parent_id", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey(QueryParent.id))
    score: Mapped[int]
    parent: Mapped[QueryParent] = relationship(back_populates="children")


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[QueryParent.__table__, QueryChild.__table__])
    yield database
    database.dispose()


def test_relationship_queries(db):
    with Eloquent.transaction(db):
        a = QueryParent.create(name="a")
        QueryParent.create(name="b")
        QueryChild.create(parent_id=a.id, score=10)
        assert QueryParent.has("children").first() is a
        assert QueryParent.doesnt_have("children").first().name == "b"
        assert QueryParent.where_doesnt_have("children", QueryChild.score > 20).count() == 2
        assert QueryParent.where_related_count("children", "=", 1).first() is a
        assert len(QueryParent.with_scoped_related("children", QueryChild.score == 10).where("id", a.id).first().children) == 1
        assert {item.name: stats["children"] for item, stats in
                QueryParent.relation_stats(children=RelationStat("children"))} == {"a": 1, "b": 0}
        with pytest.raises(ValueError):
            QueryParent.has("missing")


def test_scope_pagination_streaming(db):
    with Eloquent.transaction(db):
        for name in ("a", "b", "c"):
            QueryParent.create(name=name)
        assert QueryParent.scope("named", "b").first().name == "b"
        page = QueryParent.simple_paginate(per_page=2)
        assert [item.name for item in page["data"]] == ["a", "b"]
        assert page["has_more"]
        assert [len(items) for items in QueryParent.chunks(2)] == [2, 1]
        assert [item.name for item in QueryParent.lazy(2)] == ["a", "b", "c"]
