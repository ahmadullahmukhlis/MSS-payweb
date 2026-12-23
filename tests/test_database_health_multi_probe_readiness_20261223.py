
import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_health import (probe_samples,probe_summary,sampled_readiness,require_database_ready,pool_headroom,schema_ready_for,require_schema,session_pending_types,readiness_checks,require_readiness_inventory)

def test_readiness():
    db=Database("sqlite://")
    try:
        db.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
        engine=db.engine
        assert len(probe_samples(engine,count=2))==2
        assert probe_summary([{"ok":True,"elapsed_ms":2},{"ok":True,"elapsed_ms":4}])["median_ms"]==3
        assert sampled_readiness(engine,count=2)["ready"]
        assert require_database_ready(engine,required_tables=["sample"])["ready"]
        assert pool_headroom(engine) is None
        assert schema_ready_for(engine,{"sample":["id"]})
        assert require_schema(engine,{"sample":["id"]})["ready"]
        with db.transaction() as s:
            assert session_pending_types(s)=={"new":{},"dirty":{},"deleted":{}}
        assert readiness_checks(engine,required_tables=["sample"]).ready()
        assert require_readiness_inventory({"main":engine})["main"]["ready"]
        with pytest.raises(RuntimeError):
            require_schema(engine,{"missing":["id"]})
        with pytest.raises(RuntimeError):
            require_database_ready(engine,required_tables=["missing"])
        assert not readiness_checks(engine,required_tables=["missing"]).ready()
    finally:
        db.dispose()
