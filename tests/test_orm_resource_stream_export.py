import pytest
from pyweb import orm_resource_stream_export as api

from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Model


class ResourceStreamExport(Model):
    __tablename__ = "test_resource_stream_export"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    team: Mapped[int]
    private: Mapped[str]
    __hidden__ = ("private",)


@pytest.fixture
def rows():
    return [ResourceStreamExport(id=i, name=str(i), team=i % 2, private="hidden") for i in range(1, 4)]


def test_ndjson(rows):
    assert list(api.ndjson(rows[:1], ["id", "private"])) == [b'{"id": 1}\n']


def test_array(rows):
    import json
    assert json.loads(b"".join(api.array_chunks(rows, ["id"]))) == [{"id": 1}, {"id": 2}, {"id": 3}]


def test_batches(rows):
    assert list(map(len, api.byte_batches(rows, ["id"], maximum=20))) == [20, 10]


def test_export(rows):
    with pytest.raises(ValueError):
        api.export_bytes(rows, ["id"], maximum=20)


def test_sequence(rows):
    assert next(api.json_sequence(rows, ["id"])).startswith(b"\x1e{")


def test_limit(rows):
    with pytest.raises(ValueError):
        list(api.ndjson(rows, ["id"], limit=2))
