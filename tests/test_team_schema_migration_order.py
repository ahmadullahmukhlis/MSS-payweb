from importlib.resources import files
from io import StringIO
import re
import pytest
from sqlalchemy import create_engine,inspect,event,Column,Integer,MetaData,Table
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.teams import Team,TeamMember,TeamInvite

ROOT=files("pyweb").joinpath("templates","application","database","migrations")
TEAM="0014a_team_schema.py.tmpl"
ECOSYSTEM="0015_ecosystem_services.py.tmpl"

def load(name):
    scope={}
    exec(compile(ROOT.joinpath(name).read_text(),name,"exec"),scope)
    return scope

def test_order():
    names=sorted(p.name for p in ROOT.iterdir() if p.name[0].isdigit())
    assert names.index(TEAM)+1==names.index(ECOSYSTEM)

@pytest.mark.parametrize("dialect",["postgresql","mysql"])
def test_offline_ddl_order(dialect):
    out=StringIO()
    op=Operations(MigrationContext.configure(dialect_name=dialect,opts={"as_sql":True,"output_buffer":out}))
    load(TEAM)["upgrade"](op)
    load(ECOSYSTEM)["upgrade"](op)
    sql=out.getvalue()
    assert sql.index("CREATE TABLE pyweb_teams")<sql.index("CREATE TABLE pyweb_active_teams")
    assert sql.index("CREATE TABLE pyweb_teams")<sql.index("CREATE TABLE pyweb_team_members")
    assert sql.index("CREATE TABLE pyweb_teams")<sql.index("CREATE TABLE pyweb_team_invites")

@pytest.fixture
def conn():
    engine=create_engine("sqlite://")
    @event.listens_for(engine,"connect")
    def enable_fk(raw,_):
        raw.execute("PRAGMA foreign_keys=ON")
    with engine.begin() as c:
        meta=MetaData()
        from sqlalchemy import String
        Table("users",meta,Column("id",Integer,primary_key=True))
        Table("auth_tokens",meta,Column("digest",String(64),primary_key=True))
        meta.create_all(c)
        yield c
    engine.dispose()

@pytest.mark.parametrize("model",[Team,TeamMember,TeamInvite])
def test_model_schema(conn,model):
    op=Operations(MigrationContext.configure(conn))
    load(TEAM)["upgrade"](op)
    table=model.__table__;info=inspect(conn)
    assert {c["name"]:c["nullable"] for c in info.get_columns(table.name)}=={c.name:c.nullable for c in table.columns}
    assert set(info.get_pk_constraint(table.name)["constrained_columns"])=={c.name for c in table.primary_key.columns}
    assert {i["name"] for i in info.get_indexes(table.name)}=={i.name for i in table.indexes}

def test_active_team_foreign_keys(conn):
    op=Operations(MigrationContext.configure(conn))
    load(TEAM)["upgrade"](op);load(ECOSYSTEM)["upgrade"](op)
    assert {f["referred_table"] for f in inspect(conn).get_foreign_keys("pyweb_active_teams")}=={"users","pyweb_teams"}

def test_rollback_dependency_order(conn):
    op=Operations(MigrationContext.configure(conn))
    t,e=load(TEAM),load(ECOSYSTEM)
    t["upgrade"](op);e["upgrade"](op)
    e["downgrade"](op);t["downgrade"](op)
    assert set(inspect(conn).get_table_names())=={"users","auth_tokens"}

def test_team_cascade(conn):
    op=Operations(MigrationContext.configure(conn))
    load(TEAM)["upgrade"](op);load(ECOSYSTEM)["upgrade"](op)
    from sqlalchemy import text
    conn.execute(text("INSERT INTO users (id) VALUES (1),(2)"))
    conn.execute(text("INSERT INTO pyweb_teams (id,owner_id,name) VALUES (1,1,'demo')"))
    conn.execute(text("INSERT INTO pyweb_team_members (team_id,user_id,role) VALUES (1,2,'member')"))
    conn.execute(text("INSERT INTO pyweb_active_teams (user_id,team_id) VALUES (2,1)"))
    conn.execute(text("DELETE FROM users WHERE id=1"))
    for table in ("pyweb_teams","pyweb_team_members","pyweb_active_teams"):
        assert conn.scalar(text("SELECT COUNT(*) FROM "+table))==0

def test_invite_cascade(conn):
    op=Operations(MigrationContext.configure(conn));load(TEAM)["upgrade"](op)
    from sqlalchemy import text
    conn.execute(text("INSERT INTO users (id) VALUES (1)"))
    conn.execute(text("INSERT INTO pyweb_teams (id,owner_id,name) VALUES (1,1,'demo')"))
    conn.execute(text("INSERT INTO pyweb_team_invites (digest,team_id,email,role,expires) VALUES ('abc',1,'a@example.org','member',100)"))
    conn.execute(text("DELETE FROM pyweb_teams WHERE id=1"))
    assert conn.scalar(text("SELECT COUNT(*) FROM pyweb_team_invites"))==0
