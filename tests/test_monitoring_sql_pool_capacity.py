from pyweb.database import Database
from pyweb.monitoring_sql_pool_capacity import pool_snapshot
def test_snapshot():
    db=Database("sqlite://")
    result=pool_snapshot(db)
    assert result["type"]==type(db.engine.pool).__name__
    assert "url" not in result
