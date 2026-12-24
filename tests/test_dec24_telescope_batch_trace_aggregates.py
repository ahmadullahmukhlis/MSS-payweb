import pytest
from pyweb import Database
from pyweb.watchers import WatcherEntry
from pyweb.telescope_trace_summary import trace_summaries,trace_summary

A,B,C="a"*32,"b"*32,"c"*32

@pytest.fixture
def db():
    db=Database("sqlite://")
    WatcherEntry.__table__.create(db.engine)
    with db.transaction() as s:
        for correlation,kind,outcome,stamp,duration in [
            (A,"query","ok",100,5),(A,"query","error",110,10),(A,"log","ok",110,2),
            (B,"query","error",120,9),(C,"query","ok",100,20)]:
            s.add(WatcherEntry(correlation=correlation,kind=kind,action="execute",outcome=outcome,
                duration_ms=duration,slow=False,status=None,count=1,recorded=stamp))
    yield db
    db.engine.dispose()

def test_scope_order_and_equivalence(db):
    rows=trace_summaries(db,1,[B,A,"d"*32],lambda *a:True)
    assert list(rows)==[B,A,"d"*32]
    assert rows[A]==trace_summary(db,1,A,lambda *a:True)
    assert rows[B]["errors"]==1
    assert rows["d"*32]["events"]==0

def test_time_window_and_kind_filter(db):
    rows=trace_summaries(db,1,[A,B],lambda *a:True,start=110,end=120,kinds=["query"])
    assert rows[A]["events"]==rows[A]["errors"]==1
    assert rows[A]["groups"][0]["total_duration_ms"]==10
    assert rows[B]["events"]==0

def test_denial_before_database():
    with pytest.raises(PermissionError):
        trace_summaries(None,1,[A,B],lambda u,c:c==A)

@pytest.mark.parametrize("options",[{"start":True},{"start":20,"end":20},{"kinds":["unknown"]},{"kinds":["query","query"]}])
def test_invalid_filters(options):
    with pytest.raises(ValueError):
        trace_summaries(None,1,[A],lambda *a:True,**options)

@pytest.mark.parametrize("ids",[[],[A,A],["invalid"]])
def test_invalid_inventory(ids):
    with pytest.raises(ValueError):
        trace_summaries(None,1,ids,lambda *a:True)

def test_async_authorizer_rejected():
    async def authorize(*a):
        return True
    with pytest.raises(TypeError):
        trace_summaries(None,1,[A],authorize)
