import pytest
from pyweb import Database
from pyweb.queue_supervision import Worker
from pyweb.horizon_worker_selection import worker_selection
def test_worker_selection_excludes_unselected_and_denied_workers():
    db=Database("sqlite://");Worker.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([Worker(id="a"*32,state="busy",paused=True,started=1,seen=1,expires=10),Worker(id="b"*32,state="idle",paused=False,started=1,seen=1,expires=20)])
        with pytest.raises(PermissionError):worker_selection(db,1,["a"*32,"b"*32],lambda u,i:i.startswith("a"),now=10)
        result=worker_selection(db,1,["a"*32,"c"*32],lambda *a:True,now=10)
        assert result["workers"][0]["state"]=="stale"
        assert result["workers"][0]["pause_requested"] is True
        assert result["missing"]==["c"*32]
        assert len(result["workers"])==1
    finally:db.engine.dispose()
