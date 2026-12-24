from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.broadcast_shared_presence import Presence,PresenceMember
from pyweb.reverb_presence_retention import presence_prune_selection

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        PresenceMember.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def service():
    db=DB()
    with db.transaction() as s:
        for channel,connection,expires in [("a","1",99),("a","2",100),("a","3",101),("b","1",98),("other","1",1)]:
            s.add(PresenceMember(channel=channel,connection=connection,subject="u",expires=expires))
    yield Presence(db,lambda *a:True,clock=lambda:100)
    db.engine.dispose()

def test_dry_run_and_global_budget(service):
    options=dict(actor=1,authorize=lambda *a:True,limit=2)
    assert presence_prune_selection(service,["a","b"],dry_run=True,**options)=={
        "removed":0,"selected":2,"more":True,"cutoff":100}
    assert presence_prune_selection(service,["a","b"],**options)["removed"]==2
    assert presence_prune_selection(service,["a","b"],**options)["removed"]==1
    with service.db.transaction() as s:
        assert s.get(PresenceMember,("a","3")) is not None
        assert s.get(PresenceMember,("other","1")) is not None

def test_denied_selection_has_no_effect(service):
    with pytest.raises(PermissionError):
        presence_prune_selection(service,["a","b"],actor=1,authorize=lambda u,c:c=="a")
    assert presence_prune_selection(service,["a","b"],actor=1,authorize=lambda *a:True)["removed"]==3

def test_invalid_selection(service):
    for channels in ([],["a","a"],[[]]):
        with pytest.raises(ValueError):
            presence_prune_selection(service,channels,actor=1,authorize=lambda *a:True)
