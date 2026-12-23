import pytest
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session, selectinload
from pyweb.orm_lazy_load_guard import guard_lazy_loads, LazyLoadViolation


class Base(DeclarativeBase):
    pass


class Parent(Base):
    __tablename__ = "lazy_guard_parent"
    id: Mapped[int] = mapped_column(primary_key=True)
    children: Mapped[list["Child"]] = relationship()


class Child(Base):
    __tablename__ = "lazy_guard_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("lazy_guard_parent.id"))


@pytest.fixture
def engine():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s, s.begin():
        s.add_all([Parent(children=[Child()]), Parent(children=[Child()])])
    yield engine
    engine.dispose()


def test_prevent_and_cleanup(engine):
    with Session(engine) as s:
        row = s.get(Parent, 1)
        with guard_lazy_loads(s) as report:
            with pytest.raises(LazyLoadViolation):
                _ = row.children
        assert report.snapshot()["blocked"] == 1
        assert len(row.children) == 1
        assert report.lazy_loads == 1


def test_eager_allowed(engine):
    with Session(engine) as s, guard_lazy_loads(s) as report:
        rows = s.scalars(select(Parent).options(selectinload(Parent.children))).all()
        assert sum(len(p.children) for p in rows) == 2
        assert report.eager_loads == 1 and report.lazy_loads == 0


def test_observe_allowlist_and_budget(engine):
    with Session(engine) as s:
        rows = s.scalars(select(Parent).order_by(Parent.id)).all()
        with guard_lazy_loads(s, allowed=[(Parent,"children")], max_lazy=1) as report:
            assert len(rows[0].children) == 1
            with pytest.raises(LazyLoadViolation, match="budget"):
                _ = rows[1].children
        assert report.lazy_loads == 2
        assert list(report.snapshot()["paths"].values()) == [2]


def test_session_isolation(engine):
    with Session(engine) as a, Session(engine) as b:
        with guard_lazy_loads(a) as report:
            assert len(b.get(Parent, 1).children) == 1
        assert report.relationship_loads == 0


def test_column_refresh_guard(engine):
    with Session(engine) as s:
        row = s.get(Parent, 1)
        s.expire(row, ["id"])
        with guard_lazy_loads(s, prevent_column_loads=True) as report:
            with pytest.raises(LazyLoadViolation, match="column"):
                _ = row.id
        assert report.column_loads == 1


def test_invalid_allowlist(engine):
    with Session(engine) as s:
        with pytest.raises(ValueError):
            with guard_lazy_loads(s, allowed=[(Parent,"missing")]):
                pytest.fail("invalid policy admitted")
