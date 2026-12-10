import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_view_inventory_contract import require_views
def test_views():
    db=Database("sqlite://")
    with db.engine.begin() as c:c.execute(text("CREATE VIEW report AS SELECT 1 AS value"))
    assert require_views(db,["report"])==["report"]
    with pytest.raises(ValueError):require_views(db,["missing"])
