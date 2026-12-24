from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from pyweb.request_diagnostics import RequestEntry
from pyweb.watchers import WatcherEntry
from pyweb.telescope_retention import retention_confirmable_preview,retention_confirmed_apply

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        for m in (RequestEntry,WatcherEntry):m.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

def request(id,stamp):
    return RequestEntry(id=id,request_id=str(id),route="/",method="GET",status=200,
                        duration_ms=1,queries=0,incomplete=False,recorded=stamp)

@pytest.fixture
def db():
    db=DB()
    with db.transaction() as s:
        s.add_all([request(1,10),request(2,9),request(3,86400)])
        s.add(WatcherEntry(id=1,correlation="a"*32,kind="query",action="execute",outcome="ok",
                           duration_ms=1,slow=False,status=None,count=1,recorded=1))
    yield db
    db.engine.dispose()

OPTIONS=dict(actor=1,authorize=lambda *a:True,now=172800,limit=1)
DAYS={"requests":1,"watchers":1}

def test_preview_and_confirmed_oldest_first(db):
    preview=retention_confirmable_preview(db,DAYS,**OPTIONS)
    assert preview["tables"]["requests"]=={"eligible":1,"more":True,"cutoff":86400}
    assert preview["tables"]["watchers"]["eligible"]==1
    result=retention_confirmed_apply(db,DAYS,expected=preview["digest"],**OPTIONS)
    assert result["requests"]["deleted"]==result["watchers"]["deleted"]==1
    with db.transaction() as s:
        assert list(s.scalars(select(RequestEntry.id).order_by(RequestEntry.id)))==[1,3]

def test_changed_selection_does_not_delete_other_table(db):
    preview=retention_confirmable_preview(db,DAYS,**OPTIONS)
    with db.transaction() as s:s.add(request(4,0))
    with pytest.raises(ValueError,match="changed"):
        retention_confirmed_apply(db,DAYS,expected=preview["digest"],**OPTIONS)
    with db.transaction() as s:
        assert s.get(WatcherEntry,1) is not None
        assert s.get(RequestEntry,2) is not None

def test_denial_before_reads(db):
    before=db.calls
    with pytest.raises(PermissionError):
        retention_confirmable_preview(db,DAYS,**{**OPTIONS,"authorize":lambda a,n,*_:n=="requests"})
    assert db.calls==before

def test_confirm_requires_delete_permission(db):
    preview=retention_confirmable_preview(db,DAYS,**OPTIONS)
    with pytest.raises(PermissionError):
        retention_confirmed_apply(db,DAYS,expected=preview["digest"],**{**OPTIONS,"authorize":lambda a,n,action,c:action=="preview"})

def test_invalid_digest_and_time(db):
    with pytest.raises(ValueError):retention_confirmed_apply(db,DAYS,expected="é"*64,**OPTIONS)
    with pytest.raises(ValueError):retention_confirmable_preview(db,DAYS,**{**OPTIONS,"now":2**63})
