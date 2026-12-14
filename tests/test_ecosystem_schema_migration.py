from importlib.resources import files
from sqlalchemy import create_engine,inspect,MetaData,Table,Column,Integer,String
from alembic.migration import MigrationContext
from alembic.operations import Operations
def test_upgrade_and_rollback_of_explicit_ecosystem_tables():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    Table("users",metadata,Column("id",Integer,primary_key=True))
    Table("auth_tokens",metadata,Column("digest",String(64),primary_key=True))
    Table("pyweb_teams",metadata,Column("id",Integer,primary_key=True))
    metadata.create_all(engine)
    scope={}
    src=files("pyweb").joinpath("templates","application","database","migrations","0015_ecosystem_services.py.tmpl").read_text()
    exec(compile(src,"migration","exec"),scope)
    with engine.begin() as conn:
        op=Operations(MigrationContext.configure(conn));scope["upgrade"](op)
        tables=set(inspect(conn).get_table_names())
        assert len(tables)==12
        assert "pyweb_personal_tokens" in tables
        assert inspect(conn).get_foreign_keys("pyweb_personal_tokens")[0]["referred_table"]=="users"
        scope["downgrade"](op)
        assert set(inspect(conn).get_table_names())=={"users","auth_tokens","pyweb_teams"}
    engine.dispose()
