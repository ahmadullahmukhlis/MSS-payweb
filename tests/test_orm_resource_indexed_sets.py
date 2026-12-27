import pytest
from pyweb import orm_resource_indexed_sets as api

from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class ResourceIndexedSets(Model):
    __tablename__ = "test_resource_indexed_sets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    team: Mapped[int]
    private: Mapped[str]
    __hidden__ = ("private",)


@pytest.fixture
def rows():
    return [ResourceIndexedSets(id=i, name=str(i), team=i % 2, private="hidden") for i in range(1, 4)]


def test_duplicate(rows):
    with pytest.raises(ValueError):
        api.index_by(rows, "team", ["name"])


def test_group(rows):
    assert api.group_by(rows, "team", ["id", "private"])[1] == [{"id": 1}, {"id": 3}]


def test_lookup(rows):
    assert api.lookup(rows, "id", ["name"], [3, 4]) == [{"name": "3"}, None]


def test_missing(rows):
    assert api.missing(rows, "id", [2, 4, 4]) == [4]


def test_changes(rows):
    assert api.changes(rows[:2], rows[1:], "id", ["id"]) == {"added": {3: {"id": 3}}, "removed": [1], "changed": {}}


def test_hidden(rows):
    with pytest.raises(ValueError):
        api.index_by(rows, "private", ["id"])
