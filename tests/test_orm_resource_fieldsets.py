import pytest
from pyweb import orm_resource_fieldsets as api

from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class ResourceFieldsets(Model):
    __tablename__ = "test_resource_fieldsets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    team: Mapped[int]
    private: Mapped[str]
    __hidden__ = ("private",)


@pytest.fixture
def rows():
    return [ResourceFieldsets(id=i, name=str(i), team=i % 2, private="hidden") for i in range(1, 4)]


def test_parse(rows):
    with pytest.raises(ValueError):
        api.parse_fields("id,id", ["id"])


def test_defaults(rows):
    assert api.effective_fields(None, allowed=["name", "id"], defaults=["name"], required=["id"]) == ("id", "name")


def test_aliases(rows):
    with pytest.raises(ValueError):
        api.alias_fields(rows[0], ["id", "name"], {"id": "name"})


def test_policy(rows):
    assert api.authorized_fields(rows[0], ["id", "private", "name"], actor=1, authorize=lambda a, r, k: k != "name") == {"id": 1}


def test_document(rows):
    assert api.fieldset_document(rows[0], "name,private", allowed=["name", "private"], defaults=[], aliases={"name": "label"}) == {"data": {"label": "1"}}
