from pyweb import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.watchers import WatcherEntry
from pyweb.telescope_retention import prune_batch
from sqlalchemy import select,func
import pytest

def test_bounded_deletion_preserves_recent_data():
    db=Database("sqlite://")
    for model in (RequestEntry,WatcherEntry):model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for i,stamp in enumerate([1,2,199999]):
                s.add(RequestEntry(request_id=f"{i:032x}",route="/",method="GET",status=200,duration_ms=0,queries=0,incomplete=False,recorded=stamp))
                s.add(WatcherEntry(correlation="a"*32,kind="query",action="execute",outcome="ok",duration_ms=0,slow=False,status=None,count=1,recorded=stamp))
        assert prune_batch(db,days=1,limit=1,now=200000)["more"]
        result=prune_batch(db,days=1,limit=1,now=200000)
        assert result["deleted"]=={"requests":1,"watchers":1} and not result["more"]
        with db.transaction() as s:
            assert s.scalar(select(func.count()).select_from(RequestEntry))==1
            assert s.scalar(select(func.count()).select_from(WatcherEntry))==1
        with pytest.raises(ValueError):prune_batch(db,limit=0)
    finally:db.engine.dispose()
