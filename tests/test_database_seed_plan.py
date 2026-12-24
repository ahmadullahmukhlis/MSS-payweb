import pytest
from sqlalchemy import String,select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_seed_plan import Seeder,SeedPlan


class SeedRow(Model):
    __tablename__="test_seed_plan_rows"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[str]=mapped_column(String(100))


def setup():
    db=Database("sqlite://")
    SeedRow.__table__.create(db.engine)
    return db


def add(label):
    def run(session,rng):
        session.add(SeedRow(value=label+str(rng.randint(0,1000000))))
        return 1
    return run


def values(db):
    with db.transaction() as s:
        return list(s.scalars(select(SeedRow.value).order_by(SeedRow.id)))


def test_dependency_order_and_reproducibility():
    plan=SeedPlan([Seeder("orders",add("orders"),("users",)),Seeder("users",add("users"))])
    db=setup()
    report=plan.run(db,actor="admin",authorize=lambda *a:True,names=["orders"],seed=42)
    assert report["order"]==("users","orders") and report["total"]==2
    other=setup()
    plan.run(other,actor="admin",authorize=lambda *a:True,seed=42)
    assert values(db)==values(other)


def test_preview_and_preflight_denial():
    db=setup()
    plan=SeedPlan([Seeder("users",add("users")),Seeder("orders",add("orders"),("users",))])
    assert plan.run(db,actor="admin",authorize=lambda *a:True,dry_run=True)["total"]==0
    with pytest.raises(PermissionError):
        plan.run(db,actor="admin",authorize=lambda a,n:n!="orders")
    assert values(db)==[]


def test_rollback_on_reported_limit():
    db=setup()
    plan=SeedPlan([Seeder("first",add("first")),Seeder("second",add("second"),("first",))])
    with pytest.raises(ValueError):
        plan.run(db,actor="admin",authorize=lambda *a:True,max_records=1)
    assert values(db)==[]


@pytest.mark.parametrize("entries",[
    [Seeder("a",add("a"),("b",))],
    [Seeder("a",add("a"),("b",)),Seeder("b",add("b"),("a",))],
    [Seeder("a",add("a")),Seeder("a",add("b"))],
])
def test_graph_validation(entries):
    with pytest.raises(ValueError):SeedPlan(entries)
