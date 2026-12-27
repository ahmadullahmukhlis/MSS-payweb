import pytest
from pyweb import orm_resource_conditional as api

from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class ResourceConditional(Model):
    __tablename__ = "test_resource_conditional"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    team: Mapped[int]
    private: Mapped[str]
    __hidden__ = ("private",)


@pytest.fixture
def rows():
    return [ResourceConditional(id=i, name=str(i), team=i % 2, private="hidden") for i in range(1, 4)]


def test_loaded(rows):
    row = type(rows[0])(id=7)
    assert api.when_loaded(row, ["id", "name"]) == {"id": 7}


def test_condition(rows):
    assert api.when(rows[0], ["name"], False) == {}


def test_null(rows):
    rows[0].name = None
    assert api.when_not_null(rows[0], ["name", "id"]) == {"id": 1}


def test_computed(rows):
    assert api.computed(rows[0], ["private", "id"], {"count": len}) == {"id": 1, "count": 1}


def test_merge(rows):
    assert api.merge_when(rows[0], ["id"], ["team"], True) == {"id": 1, "team": 1}
    with pytest.raises(ValueError):
        api.merge_when(rows[0], ["id"], ["id"], True)
