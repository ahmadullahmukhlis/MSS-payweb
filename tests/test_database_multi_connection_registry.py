from sqlalchemy import text
from pyweb.database_multi_connection_registry import Connections

def test_connections():
    registry=Connections({"default":"sqlite://","reporting":"sqlite://"})
    try:
        with registry.transaction() as s:s.execute(text("CREATE TABLE example (id INTEGER)"))
        from sqlalchemy import inspect
        assert inspect(registry.connection().engine).has_table("example")
        assert not inspect(registry.connection("reporting").engine).has_table("example")
    finally:registry.close()
