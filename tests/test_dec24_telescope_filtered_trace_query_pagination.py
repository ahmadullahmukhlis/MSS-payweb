from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.watchers import WatcherEntry
from pyweb.telescope_trace import TraceReader,trace_query_page

A,B="a"*32,"b"*32
class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        WatcherEntry.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def reader():
    db=DB()
    with db.transaction() as s:
        for i,correlation,kind,outcome,duration,stamp in [
          (1,A,"query","ok",1,99),(2,A,"query","error",10,100),(3,A,"log","error",20,100),
          (4,A,"query","error",30,101),(5,B,"query","error",50,101),(6,A,"query","error",60,102)]:
            s.add(WatcherEntry(id=i,correlation=correlation,kind=kind,action="execute",outcome=outcome,
                duration_ms=duration,slow=False,status=None,count=1,recorded=stamp))
    yield TraceReader(db,lambda *a:True)
    db.engine.dispose()

def test_filter_before_page_and_scope(reader):
    filters=dict(kinds=["query"],outcome="error",minimum_ms=10,start=100,end=102,limit=1)
    first=trace_query_page(reader,1,A,**filters)
    assert [v["id"] for v in first["events"]]==[2]
    assert first["next_after"]==2
    second=trace_query_page(reader,1,A,after=2,**filters)
    assert [v["id"] for v in second["events"]]==[4]
    assert second["next_after"] is None

def test_unfiltered_matches_existing(reader):
    assert trace_query_page(reader,1,A)==reader.get(1,A)

def test_denied_before_database():
    with pytest.raises(PermissionError):trace_query_page(TraceReader(None,lambda *a:False),1,A)

@pytest.mark.parametrize("options",[{"kinds":["unknown"]},{"after":True},{"start":10,"end":10},{"outcome":"unknown"}])
def test_invalid_query(reader,options):
    with pytest.raises(ValueError):trace_query_page(reader,1,A,**options)
