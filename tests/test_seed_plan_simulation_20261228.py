import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_seed_plan import Seeder,SeedPlan

@pytest.fixture
def db():
    db=Database("sqlite://")
    with db.transaction() as s:s.execute(text("CREATE TABLE seed_row (id INTEGER PRIMARY KEY, value INTEGER)"))
    yield db
    db.dispose()

def add(s,rng):
    s.execute(text("INSERT INTO seed_row (value) VALUES (:v)"),{"v":rng.randrange(10000)})
    return 1
def auth(**kw):return {"actor":1,"authorize":lambda *_:True,**kw}
def rows(db):
    with db.transaction() as s:return s.scalars(text("SELECT value FROM seed_row ORDER BY id")).all()

def test_simulation_checks_and_rolls_back(db):
    plan=SeedPlan([Seeder("a",add),Seeder("b",add,("a",))])
    report=plan.simulate(db,seed=7,**auth())
    assert report=={"order":("a","b"),"simulated":True,"committed":False,"counts":{"a":1,"b":1},"total":2}
    assert rows(db)==[]
    assert plan.run(db,seed=7,**auth())["total"]==2
    assert len(rows(db))==2

def test_simulation_rolls_back_budget_violation(db):
    plan=SeedPlan([Seeder("a",add),Seeder("b",add,("a",))])
    with pytest.raises(ValueError):plan.simulate(db,max_records=1,**auth())
    assert rows(db)==[]

def test_authorization_cannot_replace_admitted_callback(db):
    plan=SeedPlan([Seeder("a",add)])
    def authorize(*_):
        plan.seeders={"a":Seeder("a",lambda *_:pytest.fail("replacement"))}
        return True
    assert plan.run(db,**auth(authorize=authorize))["total"]==1

def test_reject_async_and_malformed_seed_inventory():
    async def callback(*_):return 0
    with pytest.raises(ValueError):Seeder("a",callback)
    for value in (None,{}, "invalid"):
        with pytest.raises(ValueError):SeedPlan(value)

def test_simulation_authorization_before_transaction(db):
    plan=SeedPlan([Seeder("a",lambda *_:pytest.fail("callback"))])
    with pytest.raises(PermissionError):plan.simulate(db,**auth(authorize=lambda *_:False))
