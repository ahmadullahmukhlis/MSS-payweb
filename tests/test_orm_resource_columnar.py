import pytest
from pyweb import orm_resource_columnar as api

from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class ResourceColumnar(Model):
    __tablename__ = "test_resource_columnar"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    team: Mapped[int]
    private: Mapped[str]
    __hidden__ = ("private",)


@pytest.fixture
def rows():
    return [ResourceColumnar(id=i, name=str(i), team=i % 2, private="hidden") for i in range(1, 4)]


def test_columns(rows):
    assert api.columns(rows, ["id", "private"]) == {"id": [1, 2, 3]}


def test_missing(rows):
    rows[1].name = None
    assert api.null_positions(rows, ["name"]) == {"name": [1]}


def test_dictionary(rows):
    assert api.dictionary_encode(rows, "team") == ([1, 0], [0, 1, 0])


def test_ragged(rows):
    with pytest.raises(ValueError):
        api.reconstruct({"x": [], "y": [1]})


def test_matrix(rows):
    assert api.matrix(rows[:1], ["name", "id"]) == (["name", "id"], [("1", 1)])
