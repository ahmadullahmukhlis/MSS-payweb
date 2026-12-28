import pytest
from sqlalchemy import Column, ForeignKey, Integer, Table, String, select
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


links = Table("eloquent_pivot_links", Model.metadata,
    Column("parent_id", ForeignKey("eloquent_pivot_parents.id"), primary_key=True),
    Column("child_id", ForeignKey("eloquent_pivot_children.id"), primary_key=True))
details = Table("eloquent_pivot_details", Model.metadata,
    Column("parent_id", ForeignKey("eloquent_pivot_parents.id"), primary_key=True),
    Column("child_id", ForeignKey("eloquent_pivot_children.id"), primary_key=True),
    Column("label", String, nullable=False))


class PivotParent(EloquentModel):
    __tablename__ = "eloquent_pivot_parents"
    id: Mapped[int] = mapped_column(primary_key=True)
    children: Mapped[list["PivotChild"]] = relationship(secondary=links)
    detailed_children: Mapped[list["PivotChild"]] = relationship(secondary=details)


class PivotChild(EloquentModel):
    __tablename__ = "eloquent_pivot_children"
    id: Mapped[int] = mapped_column(primary_key=True)


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[PivotParent.__table__,
        PivotChild.__table__, links, details])
    yield database
    database.dispose()


def test_pivot_mutations(db):
    with Eloquent.transaction(db) as session:
        parent = PivotParent.create()
        a, b = PivotChild.create(), PivotChild.create()
        assert parent.attach("children", a) == {"attached": 1, "detached": 0}
        assert parent.attach("children", a)["attached"] == 0
        assert parent.sync("children", [b], session=session) == {"attached": 1, "detached": 1}
        assert parent.children == [b]
        assert parent.detach("children", b)["detached"] == 1
        assert parent.children == []
        assert parent.set_pivot_attributes("detailed_children", a, {"label": "one"}, allowed={"label"})
        assert not parent.set_pivot_attributes("detailed_children", a, {"label": "two"}, allowed={"label"})
        assert session.scalar(select(details.c.label)) == "two"
        with pytest.raises(ValueError):
            parent.set_pivot_attributes("detailed_children", a, {"parent_id": 99}, allowed={"parent_id"})
        with pytest.raises(ValueError):
            parent.attach("unknown", a)


def test_rollback(db):
    with Eloquent.transaction(db):
        parent, child = PivotParent.create(), PivotChild.create()
        parent_id, child_id = parent.id, child.id
    with pytest.raises(RuntimeError, match="abort"):
        with Eloquent.transaction(db):
            PivotParent.find(parent_id).attach("children", PivotChild.find(child_id))
            raise RuntimeError("abort")
    with Eloquent.transaction(db):
        assert PivotParent.find(parent_id).children == []

def test_toggle_preserves_unselected_links(db):
    with Eloquent.transaction(db):
        p=PivotParent.create()
        a,b,c=PivotChild.create(),PivotChild.create(),PivotChild.create()
        p.attach("children",a,c)
        assert p.toggle("children",[a,b])=={"attached":1,"detached":1}
        assert {row.id for row in p.children}=={b.id,c.id}

def test_toggle_deduplicates_and_empty_is_noop(db):
    with Eloquent.transaction(db):
        p=PivotParent.create();a=PivotChild.create()
        assert p.toggle("children",[a,a])=={"attached":1,"detached":0}
        assert p.toggle("children",[])=={"attached":0,"detached":0}
        assert p.toggle("children",[a,a])=={"attached":0,"detached":1}

def test_toggle_outer_rollback(db):
    with Eloquent.transaction(db):
        p=PivotParent.create();a=PivotChild.create();p.attach("children",a);key=p.id;child=a.id
    with pytest.raises(RuntimeError):
        with Eloquent.transaction(db):
            PivotParent.find(key).toggle("children",[PivotChild.find(child)])
            raise RuntimeError("rollback")
    with Eloquent.transaction(db):
        assert [row.id for row in PivotParent.find(key).children]==[child]

def test_invalid_target_inventory(db):
    with Eloquent.transaction(db):
        p=PivotParent.create()
        for targets in (None,{}, "invalid"):
            with pytest.raises(ValueError):p.toggle("children",targets)
        assert p.children==[]

def test_toggle_rejects_nonpersistent_target(db):
    with Eloquent.transaction(db):
        p=PivotParent.create();a=PivotChild.create()
        p.attach("children",a)
        with pytest.raises(ValueError):p.toggle("children",[a,PivotChild()])
        assert p.children==[a]
