import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class CreationExample(EloquentModel):
    __tablename__ = "eloquent_guarded_creation_examples"
    __fillable__ = ("id", "name", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    score: Mapped[int]


def test_creation_api():
    db = Database("sqlite:///:memory:")
    try:
        Model.metadata.create_all(db.engine, tables=[CreationExample.__table__])
        with Eloquent.transaction(db) as session:
            draft = CreationExample.make(name="draft", score=1)
            assert inspect(draft).transient
            found = CreationExample.first_or_new({"name": "a"}, defaults={"score": 2})
            assert inspect(found).transient
            saved = CreationExample.first_or_create({"name": "a"}, defaults={"score": 2})
            assert inspect(saved).persistent
            assert CreationExample.first_or_create(session, {"name": "a"}, {"score": 3}, allowed={"name", "score"}) is saved
            assert saved.score == 2
            assert CreationExample.update_or_create({"name": "a"}, values={"score": 4}) is saved
            assert saved.score == 4
            with pytest.raises(ValueError):
                CreationExample.make(id=9, name="bad", score=0)
            with pytest.raises(ValueError):
                CreationExample.first_or_create({"id": 9}, defaults={"name": "bad", "score": 0})
            with pytest.raises(ValueError):
                CreationExample.first_or_new({"name": "a"}, defaults={"score": 1}, allowed={"name"})
    finally:
        db.dispose()
