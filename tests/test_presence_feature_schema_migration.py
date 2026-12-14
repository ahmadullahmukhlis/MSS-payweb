from importlib.resources import files
from sqlalchemy import create_engine,inspect
from alembic.migration import MigrationContext
from alembic.operations import Operations
from pyweb.broadcast_shared_presence import PresenceMember
from pyweb.persistent_feature_assignments import FeatureAssignment
def test_migration_matches_model_columns():
    engine=create_engine("sqlite://")
    source=files("pyweb").joinpath("templates","application","database","migrations","0016_presence_features.py.tmpl").read_text()
    scope={};exec(compile(source,"migration","exec"),scope)
    try:
        with engine.begin() as conn:
            op=Operations(MigrationContext.configure(conn));scope["upgrade"](op)
            for model in (PresenceMember,FeatureAssignment):
                table=model.__table__;info=inspect(conn)
                actual={c["name"]:c["nullable"] for c in info.get_columns(table.name)}
                assert actual=={c.name:c.nullable for c in table.columns}
                assert set(info.get_pk_constraint(table.name)["constrained_columns"])=={c.name for c in table.primary_key.columns}
            scope["downgrade"](op)
            assert inspect(conn).get_table_names()==[]
    finally:engine.dispose()
