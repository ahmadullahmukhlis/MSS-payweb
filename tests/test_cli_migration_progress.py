import json
from io import StringIO
import pytest
from pyweb.cli_migration_progress import run_migration

def test_migration_summary():
    stream=StringIO()
    times=iter([1.0,1.125])
    assert run_migration(lambda:["create_products"],stream=stream,color_mode=False,clock=lambda:next(times))==["create_products"]
    assert "create_products  Applied" in stream.getvalue()
    assert "125 ms total" in stream.getvalue()

def test_rollback_json():
    stream=StringIO()
    times=iter([1.0,1.25])
    run_migration(lambda:["create_products"],rollback=True,as_json=True,stream=stream,clock=lambda:next(times))
    assert json.loads(stream.getvalue())=={"operation":"rollback","migrations":["create_products"],"count":1,"duration_ms":250}

def test_no_pending():
    stream=StringIO()
    run_migration(lambda:[],stream=stream)
    assert "Nothing to migrate" in stream.getvalue()

def test_failure_no_false_success():
    stream=StringIO()
    def fail():
        raise RuntimeError("database unavailable")
    with pytest.raises(RuntimeError):
        run_migration(fail,stream=stream)
    assert stream.getvalue()==""
